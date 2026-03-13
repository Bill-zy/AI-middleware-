import { useState, useCallback } from 'react';
import { Card, Button, Select, TextArea } from '../ui';
import type { Model, Provider } from '../../types/api';
import { api } from '../../lib/api';

interface EmbeddingsPanelProps {
  providers: Record<Provider, Model[]>;
  onError?: (error: string) => void;
}

export function EmbeddingsPanel({ providers, onError }: EmbeddingsPanelProps) {
  const [selectedProvider, setSelectedProvider] = useState<Provider>('openai');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [input, setInput] = useState('');
  const [embedding, setEmbedding] = useState<number[]>([]);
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
    if (!input.trim() || !selectedModel || loading) return;

    setLoading(true);
    setEmbedding([]);

    try {
      const response = await api.embeddings({
        provider: selectedProvider,
        model: selectedModel,
        input: input,
      });

      const emb = response.data[0]?.embedding || [];
      setEmbedding(emb);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to generate embedding';
      onError?.(message);
    } finally {
      setLoading(false);
    }
  }, [input, selectedProvider, selectedModel, loading, onError]);

  return (
    <Card title="Embeddings" className="h-full flex flex-col">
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
          label="Input Text"
          placeholder="Enter text to embed..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          rows={4}
        />
      </div>

      <Button
        onClick={handleGenerate}
        disabled={loading || !input.trim() || !selectedModel}
        className="mb-4"
      >
        {loading ? 'Generating...' : 'Generate Embedding'}
      </Button>

      <div className="flex-1 flex flex-col gap-2">
        <label className="text-sm text-gray-400">Embedding Vector</label>
        <div className="bg-[#252532] rounded-lg border border-[#2d2d3a] p-4 flex-1 overflow-auto">
          {embedding.length > 0 ? (
            <>
              <div className="text-sm text-gray-400 mb-2">
                Dimension: {embedding.length}
              </div>
              <pre className="text-xs text-gray-300 whitespace-pre-wrap">
                {JSON.stringify(embedding, null, 2)}
              </pre>
            </>
          ) : (
            <div className="text-gray-500 text-sm">
              Generated embedding will appear here...
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}