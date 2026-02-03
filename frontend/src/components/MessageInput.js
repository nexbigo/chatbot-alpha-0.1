import React, { useState, useRef, useEffect } from 'react';
import './MessageInput.css';
import { FiSend, FiPaperclip, FiX } from 'react-icons/fi';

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

function MessageInput({ onSend, disabled }) {
  const [message, setMessage] = useState('');
  const [attachments, setAttachments] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [attachError, setAttachError] = useState(null);
  const textareaRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [message]);

  const validateFile = (file) => {
    if (file.size > MAX_FILE_SIZE) {
      return `"${file.name}" is too large (max 25 MB)`;
    }
    if (!ACCEPT.split(',').some((t) => file.type === t || t.startsWith(file.type.split('/')[0] + '/'))) {
      return `"${file.name}" type is not allowed`;
    }
    return null;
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
    const hasContent = message.trim() || attachments.length > 0;
    if (hasContent && !disabled) {
      onSend(message.trim(), attachments.map((a) => a.file));
      setMessage('');
      setAttachments([]);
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
        <textarea
          ref={textareaRef}
          className="message-input"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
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
    </div>
  );
}

export default MessageInput;
