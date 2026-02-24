import React, { useState, useRef, useEffect } from 'react';
import './MessageInput.css';
import { FiSend, FiPaperclip, FiX, FiMic, FiEdit3 } from 'react-icons/fi';
import HandwritingPad from './HandwritingPad';

const ACCEPT = [
  'image/jpeg',
  'image/png',
  'image/gif',
  'image/webp',
  'video/mp4',
  'video/webm',
  'video/quicktime',
  'audio/mpeg',
  'audio/wav',
  'audio/ogg',
  'audio/webm',
  'audio/mp4',
  'application/pdf',
  'text/plain',
  'application/msword',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
].join(',');

const MAX_FILE_SIZE = 25 * 1024 * 1024; // 25 MB
const MAX_FILES = 5;
const SUGGESTIONS_KEY = 'chatbot_recent_prompts';

function MessageInput({ onSend, disabled }) {
  const [message, setMessage] = useState('');
  const [attachments, setAttachments] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [attachError, setAttachError] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [handwritingOpen, setHandwritingOpen] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const textareaRef = useRef(null);
  const fileInputRef = useRef(null);
  const recognitionRef = useRef(null);
  const promptHistoryRef = useRef([]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [message]);

  useEffect(() => {
    // Voice input support (Web Speech API)
    try {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRecognition) {
        const rec = new SpeechRecognition();
        rec.lang = navigator.language || 'en-US';
        rec.interimResults = true;
        rec.continuous = false;
        recognitionRef.current = rec;
        setSpeechSupported(true);
      }
    } catch {
      setSpeechSupported(false);
    }

    // Load prompt history for suggestions
    try {
      const raw = localStorage.getItem(SUGGESTIONS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          promptHistoryRef.current = parsed;
        }
      }
    } catch {
      // ignore
    }
  }, []);

  const validateFile = (file) => {
    if (file.size > MAX_FILE_SIZE) {
      return `"${file.name}" is too large (max 25 MB)`;
    }
    if (!ACCEPT.split(',').some((t) => file.type === t || t.startsWith(file.type.split('/')[0] + '/'))) {
      return `"${file.name}" type is not allowed`;
    }
    return null;
  };

  const savePromptToHistory = (text) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    const existing = promptHistoryRef.current.filter((p) => p !== trimmed);
    const updated = [trimmed, ...existing].slice(0, 50);
    promptHistoryRef.current = updated;
    try {
      localStorage.setItem(SUGGESTIONS_KEY, JSON.stringify(updated));
    } catch {
      // ignore
    }
  };

  const updateSuggestions = (value) => {
    const q = value.trim().toLowerCase();
    if (!q) {
      setSuggestions([]);
      return;
    }
    const matches = promptHistoryRef.current.filter(
      (p) => p.toLowerCase().startsWith(q) && p.toLowerCase() !== q,
    );
    setSuggestions(matches.slice(0, 5));
  };

  const handleMessageChange = (e) => {
    const value = e.target.value;
    setMessage(value);
    updateSuggestions(value);
  };

  const addFiles = (fileList) => {
    if (!fileList || !fileList.length) return;
    setAttachError(null);
    const next = [...attachments];
    const errs = [];
    for (let i = 0; i < fileList.length && next.length < MAX_FILES; i++) {
      const file = fileList[i];
      const err = validateFile(file);
      if (err) {
        errs.push(err);
        continue;
      }
      next.push({ file, id: `${file.name}-${file.size}-${Date.now()}` });
    }
    if (errs.length) setAttachError(errs[0]);
    if (next.length) setAttachments(next.slice(0, MAX_FILES));
  };

  const removeAttachment = (id) => {
    setAttachments((prev) => prev.filter((a) => a.id !== id));
    setAttachError(null);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const text = message.trim();
    const hasContent = text || attachments.length > 0;
    if (hasContent && !disabled) {
      onSend(text, attachments.map((a) => a.file));
      if (text) savePromptToHistory(text);
      setMessage('');
      setAttachments([]);
      setSuggestions([]);
      if (textareaRef.current) textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const onDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(e.type === 'dragenter' || e.type === 'dragover');
  };

  const onDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (disabled) return;
    const files = e.dataTransfer.files;
    addFiles(files ? Array.from(files) : []);
  };

  const onFileInputChange = (e) => {
    const files = e.target.files;
    addFiles(files ? Array.from(files) : []);
    e.target.value = '';
  };

  const handleVoiceToggle = () => {
    if (!speechSupported || !recognitionRef.current) return;
    const rec = recognitionRef.current;
    if (isRecording) {
      rec.stop();
      return;
    }
    try {
      rec.onresult = (event) => {
        let transcript = '';
        for (let i = 0; i < event.results.length; i += 1) {
          transcript += event.results[i][0].transcript;
        }
        if (!transcript) return;
        console.log("transcript", transcript);
        setMessage((prev) => {
          // const next = (prev ? `${prev} ${transcript}` : transcript).trim();
          const next = transcript.trim();
          updateSuggestions(next);
          return next;
        });
      };
      rec.onend = () => {
        setIsRecording(false);
      };
      rec.onerror = () => {
        setIsRecording(false);
      };
      rec.start();
      setIsRecording(true);
    } catch {
      setIsRecording(false);
    }
  };

  const applySuggestion = (text) => {
    setMessage(text);
    updateSuggestions(text);
    if (textareaRef.current) {
      textareaRef.current.focus();
    }
  };

  const handleHandwritingSave = (blob) => {
    if (!blob) {
      setHandwritingOpen(false);
      return;
    }
    const file = new File([blob], `handwriting-${Date.now()}.png`, { type: 'image/png' });
    addFiles([file]);
    setHandwritingOpen(false);
  };

  const canSend = (message.trim() || attachments.length > 0) && !disabled;

  return (
    <div className="message-input-container">
      {attachError && (
        <div className="message-input-attach-error" role="alert">
          {attachError}
        </div>
      )}
      {attachments.length > 0 && (
        <div className="message-input-attachments">
          {attachments.map(({ file, id }) => (
            <div key={id} className="message-input-attach-item">
              {file.type.startsWith('image/') && (
                <img
                  src={URL.createObjectURL(file)}
                  alt=""
                  className="message-input-attach-preview"
                  onLoad={(e) => URL.revokeObjectURL(e.target.src)}
                />
              )}
              <span className="message-input-attach-name" title={file.name}>
                {file.name}
              </span>
              <button
                type="button"
                className="message-input-attach-remove"
                onClick={() => removeAttachment(id)}
                aria-label="Remove attachment"
              >
                <FiX />
              </button>
            </div>
          ))}
        </div>
      )}
      <form
        onSubmit={handleSubmit}
        className={`message-input-form ${dragActive ? 'drag-active' : ''}`}
        onDragEnter={onDrag}
        onDragLeave={onDrag}
        onDragOver={onDrag}
        onDrop={onDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept={ACCEPT}
          multiple
          onChange={onFileInputChange}
          className="message-input-file-hidden"
          aria-label="Attach files"
        />
        <button
          type="button"
          className="attach-button"
          onClick={() => fileInputRef.current?.click()}
          disabled={disabled || attachments.length >= MAX_FILES}
          title="Attach image, video, audio, or document"
        >
          <FiPaperclip />
        </button>
        <button
          type="button"
          className={`attach-button ${isRecording ? 'recording' : ''}`}
          onClick={handleVoiceToggle}
          disabled={disabled || !speechSupported}
          title={
            speechSupported
              ? isRecording
                ? 'Stop recording'
                : 'Record voice as prompt'
              : 'Voice input not supported in this browser'
          }
        >
          <FiMic />
        </button>
        <button
          type="button"
          className="attach-button"
          onClick={() => setHandwritingOpen(true)}
          disabled={disabled}
          title="Handwrite your prompt"
        >
          <FiEdit3 />
        </button>
        <textarea
          ref={textareaRef}
          className="message-input"
          value={message}
          onChange={handleMessageChange}
          onKeyDown={handleKeyDown}
          placeholder={
            attachments.length >= MAX_FILES
              ? 'Max attachments reached. Type your message...'
              : 'Type your message or drag & drop files... (Enter to send)'
          }
          rows={1}
          disabled={disabled}
        />
        <button
          type="submit"
          className="send-button"
          disabled={!canSend}
        >
          <FiSend />
        </button>
      </form>
      {suggestions.length > 0 && (
        <div className="message-input-suggestions">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              className="message-input-suggestion"
              onClick={() => applySuggestion(s)}
            >
              {s}
            </button>
          ))}
        </div>
      )}
      {handwritingOpen && (
        <div className="handwriting-overlay">
          <div className="handwriting-modal">
            <HandwritingPad
              onCancel={() => setHandwritingOpen(false)}
              onSave={handleHandwritingSave}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default MessageInput;
