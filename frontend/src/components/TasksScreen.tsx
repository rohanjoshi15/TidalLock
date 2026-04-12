import { useState, useRef, useEffect } from 'react';
import { Send, User, Loader2, ChevronDown, ChevronUp, Download, Paperclip } from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  thoughtProcess?: string;
  isThinking?: boolean;
  hasArtifact?: boolean;
  artifactName?: string;
}

export function TasksScreen({ initialPrompt, onPromptHandled }: { initialPrompt?: string, onPromptHandled?: () => void }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [expandedThoughts, setExpandedThoughts] = useState<Set<string>>(new Set());

  useEffect(() => {
    if (initialPrompt) {
      setInput(initialPrompt);
      if (onPromptHandled) onPromptHandled();
    }
  }, [initialPrompt, onPromptHandled]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const toggleThought = (id: string) => {
    setExpandedThoughts((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(id)) {
        newSet.delete(id);
      } else {
        newSet.add(id);
      }
      return newSet;
    });
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const resp = await fetch("http://localhost:7860/api/upload", {
        method: "POST",
        body: formData,
      });
      const data = await resp.json();
      if (data.path) {
        setInput(prev => prev + (prev.trim() ? " " : "") + `[Attached: ${data.path}]`);
      }
    } catch(err) {
      console.error(err);
    }
    setIsUploading(false);
  };

  const handleSend = async () => {
    if (!input.trim() || isProcessing) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const currentInput = input;
    setInput('');
    setIsProcessing(true);

    const thinkingId = (Date.now() + 1).toString();
    const thinkingMessage: Message = {
      id: thinkingId,
      role: 'assistant',
      content: '',
      timestamp: new Date(),
      isThinking: true,
      thoughtProcess: 'Dispatching task to backend router...',
    };

    setMessages((prev) => [...prev, thinkingMessage]);

    try {
      const resp = await fetch("http://localhost:7860/api/tasks/send", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: {
            role: "user",
            parts: [{ type: "text", text: currentInput }]
          }
        })
      });
      const data = await resp.json();
      const taskId = data.id;

      const pollInterval = setInterval(async () => {
        try {
          const statusResp = await fetch(`http://localhost:7860/api/tasks/${taskId}`);
          const statusData = await statusResp.json();
          
          setMessages((prev) => prev.map((msg) => {
             if (msg.id === thinkingId) {
                return {
                   ...msg,
                   thoughtProcess: statusData?.log ? statusData.log.join('\n') : msg.thoughtProcess
                }
             }
             return msg;
          }));

          if (["completed", "failed", "cancelled"].includes(statusData.status.state)) {
            clearInterval(pollInterval);
            setIsProcessing(false);

            if (statusData.status.state === "completed") {
                const synthesisArtifact = statusData.artifacts?.find((a: any) => a.name === "final_synthesis");
                const finalContent = synthesisArtifact ? synthesisArtifact.parts.map((p: any) => p.text).join('\n') : "Task Completed without synthesis.";
                
                const fileRegex = /([a-zA-Z0-9_\-]+\.(docx|csv|txt|pdf|md|json))/g;
                const filesFound = [...new Set(finalContent.match(fileRegex) || [])];

                setMessages((prev) => prev.map((msg) => 
                   msg.id === thinkingId ? {
                      ...msg,
                      isThinking: false,
                      content: finalContent,
                      hasArtifact: filesFound.length > 0,
                      artifactName: filesFound.length > 0 ? filesFound[0] : undefined
                   } : msg
                ));
            } else {
                setMessages((prev) => prev.map((msg) => 
                   msg.id === thinkingId ? {
                      ...msg,
                      isThinking: false,
                      content: `Task failed: ${statusData.status.message || 'Unknown error'}`
                   } : msg
                ));
            }
          }
        } catch(e) {}
      }, 1000);
      
    } catch (e) {
      setIsProcessing(false);
      setMessages((prev) => prev.map((msg) => msg.id === thinkingId ? { ...msg, isThinking: false, content: "Failed to connect to gateway." } : msg));
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full relative">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-8 py-6 space-y-6">
        <AnimatePresence mode="popLayout">
          {messages.map((message) => (
            <motion.div
              key={message.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.3 }}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {message.role === 'assistant' && !message.isThinking && (
                <div
                  className="w-10 h-10 rounded-full flex-shrink-0 flex items-center justify-center mr-3"
                  style={{
                    background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
                  }}
                >
                  <div className="w-6 h-6 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center">
                    <div className="w-2 h-2 rounded-full bg-white" />
                  </div>
                </div>
              )}

              <div
                className={`max-w-[80%] ${
                  message.role === 'user' ? 'max-w-[60%]' : 'max-w-[75%]'
                }`}
              >
                {message.isThinking ? (
                  <div
                    className="p-4 rounded-2xl border-2 border-dashed"
                    style={{
                      backgroundColor: 'var(--tidal-glass-bg)',
                      borderColor: '#06b6d4',
                      backdropFilter: 'blur(12px)',
                    }}
                  >
                    <div className="flex items-center gap-2 mb-3">
                      <Loader2 className="w-4 h-4 animate-spin" style={{ color: '#06b6d4' }} />
                      <span className="text-sm" style={{ color: '#06b6d4' }}>
                        Executing Task Graph...
                      </span>
                    </div>
                    <pre
                      className="text-xs whitespace-pre-wrap"
                      style={{ fontFamily: 'var(--font-mono)', color: '#cbd5e1' }}
                    >
                      {message.thoughtProcess}
                    </pre>
                  </div>
                ) : (
                  <div
                    className="rounded-2xl p-4"
                    style={{
                      backgroundColor:
                        message.role === 'user'
                          ? '#3b82f6'
                          : 'var(--tidal-glass-bg)',
                      border:
                        message.role === 'assistant'
                          ? '1px solid var(--tidal-glass-border)'
                          : 'none',
                      backdropFilter: message.role === 'assistant' ? 'blur(12px)' : 'none',
                      color: message.role === 'user' ? '#ffffff' : '#f1f5f9',
                    }}
                  >
                    {message.thoughtProcess && message.role === 'assistant' && (
                      <button
                        onClick={() => toggleThought(message.id)}
                        className="flex items-center gap-2 text-xs mb-2 opacity-60 hover:opacity-100 transition-opacity"
                        style={{ color: '#06b6d4' }}
                      >
                        {expandedThoughts.has(message.id) ? (
                          <ChevronUp className="w-3 h-3" />
                        ) : (
                          <ChevronDown className="w-3 h-3" />
                        )}
                        View thought process
                      </button>
                    )}

                    {expandedThoughts.has(message.id) && message.thoughtProcess && (
                      <div
                        className="mb-3 p-3 rounded-lg border"
                        style={{
                          backgroundColor: 'rgba(0, 0, 0, 0.3)',
                          borderColor: 'var(--tidal-glass-border)',
                        }}
                      >
                        <pre
                          className="text-xs whitespace-pre-wrap"
                          style={{ fontFamily: 'var(--font-mono)', color: '#cbd5e1' }}
                        >
                          {message.thoughtProcess}
                        </pre>
                      </div>
                    )}

                    <div className="text-sm leading-relaxed" style={{ color: message.role === 'user' ? '#ffffff' : '#f1f5f9' }}>{message.content}</div>

                    {message.hasArtifact && message.artifactName && (
                      <a
                        href={`http://localhost:7860/api/download/${message.artifactName}`}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-3 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs transition-all decoration-none"
                        style={{
                          backgroundColor: 'rgba(6, 182, 212, 0.1)',
                          border: '1px solid #06b6d4',
                          color: '#06b6d4',
                          textDecoration: 'none'
                        }}
                      >
                        <Download className="w-3 h-3" />
                        Download {message.artifactName}
                      </a>
                    )}

                    <div className="text-xs opacity-50 mt-2" style={{ color: message.role === 'user' ? '#e0e7ff' : '#cbd5e1' }}>
                      {message.timestamp.toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </div>
                  </div>
                )}
              </div>

              {message.role === 'user' && (
                <div
                  className="w-10 h-10 rounded-full flex-shrink-0 flex items-center justify-center ml-3"
                  style={{
                    backgroundColor: 'rgba(100, 116, 139, 0.4)',
                    border: '1px solid var(--tidal-glass-border)',
                  }}
                >
                  <User className="w-5 h-5" style={{ color: '#e2e8f0' }} />
                </div>
              )}
            </motion.div>
          ))}
        </AnimatePresence>
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="p-6 border-t" style={{ borderColor: 'var(--tidal-glass-border)' }}>
        <div className="max-w-4xl mx-auto">
          <div
            className="flex gap-3 p-4 rounded-2xl"
            style={{
              backgroundColor: 'var(--tidal-glass-bg)',
              border: '1px solid var(--tidal-glass-border)',
              backdropFilter: 'blur(12px)',
            }}
          >
            <input
              type="file"
              id="file-upload"
              className="hidden"
              onChange={handleFileUpload}
              accept=".pdf,.docx,.xlsx,.txt,.csv"
            />
            <button
              onClick={() => document.getElementById('file-upload')?.click()}
              disabled={isUploading || isProcessing}
              className="p-3 rounded-xl transition-all disabled:opacity-50"
              style={{ backgroundColor: 'rgba(100, 116, 139, 0.3)' }}
            >
              {isUploading ? <Loader2 className="w-5 h-5 animate-spin" style={{ color: '#cbd5e1' }} /> : <Paperclip className="w-5 h-5 text-slate-300" />}
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Describe your task..."
              disabled={isProcessing}
              className="flex-1 bg-transparent border-none outline-none"
              style={{ fontFamily: 'var(--font-ui)', color: '#f1f5f9', caretColor: '#06b6d4' }}
            />
            <button
              onClick={handleSend}
              disabled={!input.trim() || isProcessing}
              className="px-5 py-2 rounded-xl transition-all flex items-center gap-2 disabled:opacity-30 disabled:cursor-not-allowed"
              style={{
                background: input.trim() && !isProcessing
                  ? 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)'
                  : 'rgba(100, 116, 139, 0.3)',
                color: 'white',
              }}
            >
              {isProcessing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
              Send
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
