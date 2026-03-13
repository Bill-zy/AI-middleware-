import { useState, useCallback, useEffect } from 'react';
import { Card, Button, Select, TextArea } from '../ui';
import type { Model, Provider, Message } from '../../types/api';
import { api } from '../../lib/api';

interface ChatPanelProps {
  providers: Record<Provider, Model[]>;
  onError?: (error: string) => void;
}

export function ChatPanel({ providers, onError }: ChatPanelProps) {
  const [selectedProvider, setSelectedProvider] = useState<Provider>('openai');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [messages, setMessages] = useState<Message[]>([
    { role: 'system', content: 'You are a helpful assistant.' },
  ]);
  const [newMessage, setNewMessage] = useState('');
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(2048);
  const [streaming, setStreaming] = useState(false);
  const [loading, setLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');

  const providerOptions = Object.keys(providers).map((p) => ({
    value: p,
    label: p.charAt(0).toUpperCase() + p.slice(1),
  }));

  const modelOptions = (providers[selectedProvider] || []).map((m) => ({
    value: m.id,
    label: m.name,
  }));

  useEffect(() => {
    if (modelOptions.length > 0 && !selectedModel) {
      setSelectedModel(modelOptions[0].value);
    }
  }, [modelOptions, selectedModel]);

  const handleSend = useCallback(async () => {
    if (!newMessage.trim() || !selectedModel || loading) return;

    // If streaming mode is enabled, call the streaming API
    if (streaming) {
      const userMessage: Message = { role: 'user', content: newMessage };
      const allMessages = [...messages, userMessage];
      setMessages(allMessages);
      setNewMessage('');
      setLoading(true);

      let accumulatedContent = '';

      // Call streaming API
      api.asyncChatStream(
        {
          provider: selectedProvider,
          model: selectedModel,
          messages: allMessages,
          temperature,
          max_tokens: maxTokens,
        },
        // onChunk - receive each chunk of the streaming response
        (content: string) => {
          accumulatedContent += content;
          setStreamingContent(accumulatedContent);
        },
        // onDone - streaming completed
        () => {
          // When streaming is done, add the complete message to messages
          if (accumulatedContent) {
            setMessages((prev) => [...prev, { role: 'assistant', content: accumulatedContent }]);
          }
          setLoading(false);
          setStreamingContent('');
        },
        // onError
        (error: string) => {
          onError?.(error);
          setLoading(false);
          setStreamingContent('');
        }
      );

      return;
    }

    // Non-streaming mode (original behavior)
    const userMessage: Message = { role: 'user', content: newMessage };
    setMessages((prev) => [...prev, userMessage]);
    setNewMessage('');
    setLoading(true);
    setStreamingContent('');

    try {
      const response = await api.chat({
        provider: selectedProvider,
        model: selectedModel,
        messages: [...messages, userMessage],
        temperature,
        max_tokens: maxTokens,
        stream: false,
      });

      const assistantMessage = response.choices[0]?.message;
      if (assistantMessage) {
        setMessages((prev) => [...prev, assistantMessage]);
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to get response';
      onError?.(message);
    } finally {
      setLoading(false);
      setStreamingContent('');
    }
  }, [newMessage, selectedProvider, selectedModel, messages, temperature, maxTokens, streaming, loading, onError]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <Card title="Chat Completion" className="h-full flex flex-col">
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

      <div className="flex-1 overflow-y-auto bg-[#0f0f14] rounded-lg p-4 mb-4">
        {messages
          .filter((m) => m.role !== 'system')
          .map((msg, idx) => (
            <div
              key={idx}
              className={`mb-4 ${
                msg.role === 'user' ? 'text-right' : 'text-left'
              }`}
            >
              <div
                className={`inline-block px-4 py-2 rounded-lg max-w-[80%] ${
                  msg.role === 'user'
                    ? 'bg-[#6366f1] text-white'
                    : 'bg-[#1a1a24] text-gray-200 border border-[#2d2d3a]'
                }`}
              >
                <div className="text-sm font-semibold mb-1 opacity-70">
                  {msg.role === 'user' ? 'You' : 'Assistant'}
                </div>
                {msg.content}
              </div>
            </div>
          ))}
        {streamingContent && (
          <div className="text-left">
            <div className="inline-block px-4 py-2 rounded-lg bg-[#1a1a24] text-gray-200 border border-[#2d2d3a]">
              <div className="text-sm font-semibold mb-1 opacity-70">Assistant</div>
              {streamingContent}
              <span className="animate-pulse">|</span>
            </div>
          </div>
        )}
      </div>

      <div className="flex gap-2 items-end">
        <div className="flex-1">
          <TextArea
            placeholder="Type your message..."
            value={newMessage}
            onChange={(e) => setNewMessage(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={2}
          />
        </div>
        <Button onClick={handleSend} disabled={loading || !newMessage.trim()}>
          {loading ? 'Sending...' : 'Send'}
        </Button>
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
            max="8192"
            step="256"
            value={maxTokens}
            onChange={(e) => setMaxTokens(parseInt(e.target.value))}
            className="w-full"
          />
        </div>
        <div className="flex-none flex items-center gap-2">
          <label className="text-sm text-gray-400 whitespace-nowrap">
            <input
              type="checkbox"
              checked={streaming}
              onChange={(e) => setStreaming(e.target.checked)}
              className="mr-1"
            />
            Stream Response
          </label>
        </div>
      </div>
    </Card>
  );
}