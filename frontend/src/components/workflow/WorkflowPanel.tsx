import { useState, useCallback } from 'react';
import { Card, Button, Input, TextArea } from '../ui';
import { api } from '../../lib/api';
import type { Workflow } from '../../types/api';

interface WorkflowListItem {
  name: string;
  description?: string | null;
  node_count?: number;
  created_at?: string | null;
  updated_at?: string | null;
}

interface WorkflowPanelProps {
  workflows: WorkflowListItem[];
  onRefresh?: () => void;
  onError?: (error: string) => void;
  onSuccess?: (message: string) => void;
}

export function WorkflowPanel({
  workflows,
  onRefresh,
  onError,
  onSuccess,
}: WorkflowPanelProps) {
  const [workflowName, setWorkflowName] = useState('');
  const [workflowJson, setWorkflowJson] = useState('{\n  "name": "",\n  "nodes": [],\n  "edges": []\n}');
  const [showEditor, setShowEditor] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleExecute = useCallback(async (name: string) => {
    setLoading(true);
    try {
      const workflow = await api.loadWorkflow(name);
      const result = await api.executeWorkflow({
        workflow,
        input: {},
      });
      onSuccess?.(`Workflow executed in ${result.execution_time}ms`);
      onRefresh?.();
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to execute workflow';
      onError?.(message);
    } finally {
      setLoading(false);
    }
  }, [onError, onSuccess, onRefresh]);

  const formatDate = (dateStr: string | null | undefined): string => {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return isNaN(date.getTime()) ? '-' : date.toLocaleDateString();
  };

  const handleSave = useCallback(async () => {
    try {
      const workflow = JSON.parse(workflowJson) as Workflow;
      workflow.name = workflowName;
      await api.saveWorkflow(workflow);
      onSuccess?.('Workflow saved successfully');
      setShowEditor(false);
      setWorkflowName('');
      setWorkflowJson('{\n  "name": "",\n  "nodes": [],\n  "edges": []\n}');
      onRefresh?.();
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Invalid workflow JSON';
      onError?.(message);
    }
  }, [workflowJson, workflowName, onError, onSuccess, onRefresh]);

  const handleDelete = useCallback(async (name: string) => {
    setLoading(true);
    try {
      await api.deleteWorkflow(name);
      onSuccess?.('Workflow deleted');
      onRefresh?.();
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to delete workflow';
      onError?.(message);
    } finally {
      setLoading(false);
    }
  }, [onError, onSuccess, onRefresh]);

  const handleLoad = useCallback(async (name: string) => {
    setLoading(true);
    try {
      const workflow = await api.loadWorkflow(name);
      setWorkflowJson(JSON.stringify(workflow, null, 2));
      setWorkflowName(name);
      setShowEditor(true);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to load workflow';
      onError?.(message);
    } finally {
      setLoading(false);
    }
  }, [onError]);

  return (
    <Card title="Workflow Management" className="h-full flex flex-col">
      <div className="flex justify-end mb-4">
        <Button onClick={() => setShowEditor(true)} variant="secondary">
          + New Workflow
        </Button>
      </div>

      {showEditor ? (
        <div className="flex-1 bg-[#0f0f14] rounded-lg p-4">
          <h4 className="text-base font-semibold mb-3">Workflow Editor</h4>
          <div className="mb-3">
            <Input
              label="Workflow Name"
              value={workflowName}
              onChange={(e) => setWorkflowName(e.target.value)}
              placeholder="my-workflow"
            />
          </div>
          <div className="flex-1 mb-3">
            <TextArea
              label="Workflow JSON"
              value={workflowJson}
              onChange={(e) => setWorkflowJson(e.target.value)}
              rows={12}
            />
          </div>
          <div className="flex gap-2">
            <Button onClick={handleSave} disabled={!workflowName.trim()}>
              Save Workflow
            </Button>
            <Button onClick={() => setShowEditor(false)} variant="secondary">
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <div className="flex-1 overflow-auto">
          {workflows.length === 0 ? (
            <div className="text-gray-500 text-center py-8">
              No workflows found. Create your first workflow!
            </div>
          ) : (
            <table className="w-full">
              <thead>
                <tr className="text-left text-sm text-gray-400 border-b border-[#2d2d3a]">
                  <th className="py-2 pr-3">Name</th>
                  <th className="py-2 pr-3">Nodes</th>
                  <th className="py-2 pr-3">Updated</th>
                  <th className="py-2">Actions</th>
                </tr>
              </thead>
              <tbody>
                {workflows.map((wf, index) => (
                  <tr
                    key={wf.name || `workflow-${index}`}
                    className="border-b border-[#2d2d3a]"
                  >
                    <td className="py-3 pr-3">
                      <div className="font-medium">{wf.name || '(unnamed)'}</div>
                      {wf.description && (
                        <div className="text-sm text-gray-500">{wf.description}</div>
                      )}
                    </td>
                    <td className="py-3 pr-3 text-gray-300">{wf.node_count}</td>
                    <td className="py-3 pr-3 text-gray-400 text-sm">
                      {formatDate(wf.updated_at)}
                    </td>
                    <td className="py-3">
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          onClick={() => handleExecute(wf.name)}
                          disabled={loading}
                        >
                          Run
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => handleLoad(wf.name)}
                          disabled={loading}
                        >
                          Edit
                        </Button>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => handleDelete(wf.name)}
                          disabled={loading}
                        >
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </Card>
  );
}