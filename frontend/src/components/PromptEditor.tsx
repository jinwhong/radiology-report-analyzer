import React, { useState, useEffect } from 'react';
import './PromptEditor.css';

interface PromptEditorProps {
  defaultPrompt: string;
  onPromptChange: (prompt: string) => void;
  disabled?: boolean;
}

const PromptEditor: React.FC<PromptEditorProps> = ({ 
  defaultPrompt, 
  onPromptChange, 
  disabled = false 
}) => {
  const [prompt, setPrompt] = useState(defaultPrompt);
  const [isCustom, setIsCustom] = useState(false);

  useEffect(() => {
    setPrompt(defaultPrompt);
  }, [defaultPrompt]);

  const handlePromptChange = (newPrompt: string) => {
    setPrompt(newPrompt);
    setIsCustom(newPrompt !== defaultPrompt);
    onPromptChange(newPrompt);
  };

  const resetToDefault = () => {
    setPrompt(defaultPrompt);
    setIsCustom(false);
    onPromptChange(defaultPrompt);
  };

  return (
    <div className="prompt-editor">
      <div className="prompt-editor-header">
        <h3>Translation Prompt</h3>
        <div className="prompt-controls">
          {isCustom && (
            <button
              type="button"
              onClick={resetToDefault}
              className="reset-prompt-btn"
              disabled={disabled}
            >
              Reset to Default
            </button>
          )}
          <span className={`prompt-status ${isCustom ? 'custom' : 'default'}`}>
            {isCustom ? 'Custom Prompt' : 'Default Prompt'}
          </span>
        </div>
      </div>
      
      <div className="prompt-editor-body">
        <textarea
          value={prompt}
          onChange={(e) => handlePromptChange(e.target.value)}
          className="prompt-textarea"
          placeholder="Enter your custom translation prompt..."
          disabled={disabled}
          rows={12}
        />
        
        <div className="prompt-info">
          <p className="prompt-tip">
            <strong>Tip:</strong> Use <code>{'{findings_json}'}</code> as a placeholder for the medical findings data.
          </p>
          <div className="character-count">
            {prompt.length} characters
          </div>
        </div>
      </div>
    </div>
  );
};

export default PromptEditor;