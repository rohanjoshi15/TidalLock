import { useCallback, useState } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Node,
  Edge,
  addEdge,
  Connection,
  useNodesState,
  useEdgesState,
  MarkerType,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { motion } from 'motion/react';

const initialNodes: Node[] = [
  {
    id: '1',
    type: 'default',
    data: { label: '🧠 Planner [Strategist]' },
    position: { x: 250, y: 50 },
    style: {
      backgroundColor: 'rgba(15, 23, 42, 0.8)',
      border: '2px solid rgba(6, 182, 212, 0.5)',
      borderRadius: '12px',
      padding: '16px',
      color: 'white',
      fontSize: '14px',
      fontFamily: 'var(--font-ui)',
      backdropFilter: 'blur(12px)',
      boxShadow: '0 0 20px rgba(6, 182, 212, 0.3)',
    },
  },
  {
    id: '2',
    type: 'default',
    data: { label: '🤖 Monitoring Agent' },
    position: { x: 100, y: 200 },
    style: {
      backgroundColor: 'rgba(15, 23, 42, 0.8)',
      border: '2px solid rgba(59, 130, 246, 0.5)',
      borderRadius: '12px',
      padding: '16px',
      color: 'white',
      fontSize: '14px',
      fontFamily: 'var(--font-ui)',
      backdropFilter: 'blur(12px)',
      boxShadow: '0 0 20px rgba(59, 130, 246, 0.3)',
    },
  },
  {
    id: '3',
    type: 'default',
    data: { label: '📊 Data Agent' },
    position: { x: 400, y: 200 },
    style: {
      backgroundColor: 'rgba(15, 23, 42, 0.8)',
      border: '2px solid rgba(59, 130, 246, 0.5)',
      borderRadius: '12px',
      padding: '16px',
      color: 'white',
      fontSize: '14px',
      fontFamily: 'var(--font-ui)',
      backdropFilter: 'blur(12px)',
      boxShadow: '0 0 20px rgba(59, 130, 246, 0.3)',
    },
  },
  {
    id: '4',
    type: 'default',
    data: { label: '🔍 Research Agent' },
    position: { x: 100, y: 350 },
    style: {
      backgroundColor: 'rgba(15, 23, 42, 0.8)',
      border: '2px solid rgba(59, 130, 246, 0.5)',
      borderRadius: '12px',
      padding: '16px',
      color: 'white',
      fontSize: '14px',
      fontFamily: 'var(--font-ui)',
      backdropFilter: 'blur(12px)',
      boxShadow: '0 0 20px rgba(59, 130, 246, 0.3)',
    },
  },
  {
    id: '5',
    type: 'default',
    data: { label: '✍️ Writer Agent' },
    position: { x: 400, y: 350 },
    style: {
      backgroundColor: 'rgba(15, 23, 42, 0.8)',
      border: '2px solid rgba(59, 130, 246, 0.5)',
      borderRadius: '12px',
      padding: '16px',
      color: 'white',
      fontSize: '14px',
      fontFamily: 'var(--font-ui)',
      backdropFilter: 'blur(12px)',
      boxShadow: '0 0 20px rgba(59, 130, 246, 0.3)',
    },
  },
];

const initialEdges: Edge[] = [
  {
    id: 'e1-2',
    source: '1',
    target: '2',
    animated: true,
    style: { stroke: '#06b6d4', strokeWidth: 2 },
    markerEnd: { type: MarkerType.ArrowClosed, color: '#06b6d4' },
  },
  {
    id: 'e1-3',
    source: '1',
    target: '3',
    animated: true,
    style: { stroke: '#06b6d4', strokeWidth: 2 },
    markerEnd: { type: MarkerType.ArrowClosed, color: '#06b6d4' },
  },
  {
    id: 'e2-4',
    source: '2',
    target: '4',
    animated: true,
    style: { stroke: '#3b82f6', strokeWidth: 2 },
    markerEnd: { type: MarkerType.ArrowClosed, color: '#3b82f6' },
  },
  {
    id: 'e3-5',
    source: '3',
    target: '5',
    animated: true,
    style: { stroke: '#3b82f6', strokeWidth: 2 },
    markerEnd: { type: MarkerType.ArrowClosed, color: '#3b82f6' },
  },
];

export function DAGScreen() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [isActive] = useState(true);

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  return (
    <div className="w-full h-full relative">
      <motion.div
        className="absolute top-6 left-6 z-10 px-4 py-2 rounded-lg"
        style={{
          backgroundColor: 'var(--tidal-glass-bg)',
          border: '1px solid var(--tidal-glass-border)',
          backdropFilter: 'blur(12px)',
        }}
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="flex items-center gap-2">
          <div
            className={`w-2 h-2 rounded-full ${
              isActive ? 'bg-green-400' : 'bg-gray-400'
            }`}
            style={{
              boxShadow: isActive ? '0 0 8px rgba(74, 222, 128, 0.6)' : 'none',
            }}
          />
          <span className="text-sm" style={{ color: '#e2e8f0' }}>
            {isActive ? 'Task Graph Active' : 'Idle'}
          </span>
        </div>
      </motion.div>

      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        fitView
        style={{
          backgroundColor: 'transparent',
        }}
      >
        <Background
          gap={20}
          size={1}
          color="rgba(100, 116, 139, 0.2)"
          style={{ backgroundColor: 'transparent' }}
        />
        <Controls
          style={{
            backgroundColor: 'rgba(15, 23, 42, 0.8)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '8px',
            backdropFilter: 'blur(12px)',
          }}
        />
        <MiniMap
          nodeColor={(node) => {
            if (node.id === '1') return '#06b6d4';
            return '#3b82f6';
          }}
          style={{
            backgroundColor: 'rgba(15, 23, 42, 0.8)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '8px',
            backdropFilter: 'blur(12px)',
          }}
        />
      </ReactFlow>
    </div>
  );
}
