import { useState, useCallback } from 'react';
import { Card, Button, Select, TextArea } from '../ui';
import type { Model, Provider } from '../../types/api';
import { api } from '../../lib/api';

interface CompletionPanelProps {
  providers: Record<Provider, Model[]>;
  onError?: (error: string) => void;
}

export function CompletionPanel({ providers, onError }: CompletionPanelProps) {
  const [selectedProvider, setSelectedProvider] = useState<Provider>('openai');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [prompt, setPrompt] = useState('');
  const [result, setResult] = useState('');
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(1024);
  const [loading, setLoading] = useState(false);

  const providerOptions = Object.keys(providers).map((p) => ({
    value: p,
    label: p.charAt(0).toUpperCase() + p.slice(1),
  }));

  const modelOptions = (providers[selectedProvider] || []).map((m) => ({
    value: m.id,
    label: m.name,
  }));

  useState(() => {
    if (modelOptions.length > 0 && !selectedModel) {
      setSelectedModel(modelOptions[0].value);
    }
  });

  const handleGenerate = useCallback(async () => {
    if (!prompt.trim() || !selectedModel || loading) return;

    setLoading(true);
    setResult('');

    try {
      const response = await api.complete({
        provider: selectedProvider,
        model: selectedModel,
        prompt,
        temperature,
        max_tokens: maxTokens,
      });

      const generated = response.choices[0]?.text || '';
      setResult(generated);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to generate';
      onError?.(message);
    } finally {
      setLoading(false);
    }
  }, [prompt, selectedProvider, selectedModel, temperature, maxTokens, loading, onError]);

  return (
    <Card title="Text Completion" className="h-full flex flex-col">
      <div className="flex gap-4 mb-4">
        <div className="flex-1">
          <Select
            label="Provider"
            options={providerOptions}
            value={selectedProvider}
            onChange={(e) => {
              setSelectedProvider(e.target.value as Provider);
              const newModels = providers[e.target.value as Provider] || [];
              if (newModels.length > 0) {
                setSelectedModel(newModels[0].id);
              }
            }}
          />
        </div>
        <div className="flex-1">
          <Select
            label="Model"
            options={modelOptions}
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
          />
        </div>
      </div>

      <div className="flex-1 mb-4">
        <TextArea
          label="Prompt"
          placeholder="Enter your prompt..."
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          rows={4}
        />
      </div>

      <Button
        onClick={handleGenerate}
        disabled={loading || !prompt.trim() || !selectedModel}
        className="mb-4"
      >
        {loading ? 'Generating...' : 'Generate'}
      </Button>

      <div className="flex-1">
        <TextArea
          label="Output"
          value={result}
          readOnly
          placeholder="Generated text will appear here..."
          rows={6}
        />
      </div>

      <div className="flex gap-4 mt-4 pt-4 border-t border-[#2d2d3a]">
        <div className="flex-1">
          <label className="text-sm text-gray-400 block mb-1">
            Temperature: {temperature}
          </label>
          <input
            type="range"
            min="0"
            max="2"
            step="0.1"
            value={temperature}
            onChange={(e) => setTemperature(parseFloat(e.target.value))}
            className="w-full"
          />
        </div>
        <div className="flex-1">
          <label className="text-sm text-gray-400 block mb-1">
            Max Tokens: {maxTokens}
          </label>
          <input
            type="range"
            min="256"
            max="4096"
            step="256"
            value={maxTokens}
            onChange={(e) => setMaxTokens(parseInt(e.target.value))}
            className="w-full"
          />
        </div>
      </div>
    </Card>
  );
}