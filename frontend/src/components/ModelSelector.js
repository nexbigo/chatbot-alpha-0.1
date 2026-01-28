import React, { useState, useEffect } from 'react';
import './ModelSelector.css';
import { FiChevronDown } from 'react-icons/fi';
import { getModels } from '../services/api';

function ModelSelector({ selectedModel, onModelChange }) {
  const [models, setModels] = useState([]);
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    loadModels();
  }, []);

  const loadModels = async () => {
    try {
      const data = await getModels();
      setModels(data.models || []);
    } catch (error) {
      console.error('Error loading models:', error);
    }
  };

  const selectedModelData = models.find(m => m.id === selectedModel) || { name: 'Select Model' };

  return (
    <div className="model-selector">
      <button
        className="model-selector-button"
        onClick={() => setIsOpen(!isOpen)}
      >
        <span>{selectedModelData.name}</span>
        <FiChevronDown className={`chevron ${isOpen ? 'open' : ''}`} />
      </button>
      {isOpen && (
        <>
          <div className="model-dropdown-overlay" onClick={() => setIsOpen(false)} />
          <div className="model-dropdown">
            {models.map((model) => (
              <button
                key={model.id}
                className={`model-option ${model.id === selectedModel ? 'selected' : ''}`}
                onClick={() => {
                  onModelChange(model.id);
                  setIsOpen(false);
                }}
              >
                <div className="model-name">{model.name}</div>
                <div className="model-type">{model.type}</div>
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default ModelSelector;
