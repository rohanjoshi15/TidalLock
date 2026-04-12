import { useState } from 'react';
import { MessageSquare, Network, Activity, Sparkles } from 'lucide-react';
import { motion } from 'motion/react';
import { HomeScreen } from './components/HomeScreen';
import { TasksScreen } from './components/TasksScreen';
import { DAGScreen } from './components/DAGScreen';
import { IntelliVueScreen } from './components/IntelliVueScreen';

type Screen = 'home' | 'tasks' | 'dag' | 'intellivue';

interface NavItem {
  id: Screen;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const navItems: NavItem[] = [
  { id: 'home', label: 'TidalLock', icon: Sparkles },
  { id: 'tasks', label: 'Tasks', icon: MessageSquare },
  { id: 'dag', label: 'DAG View', icon: Network },
  { id: 'intellivue', label: 'IntelliVue Monitor', icon: Activity },
];

export default function App() {
  const [activeScreen, setActiveScreen] = useState<Screen>('home');
  const [taskPrompt, setTaskPrompt] = useState<string>('');

  const handleQuickAction = (prompt: string) => {
    setTaskPrompt(prompt);
    setActiveScreen('tasks');
  };

  return (
    <div
      className="w-full h-full flex overflow-hidden"
      style={{
        background: 'linear-gradient(135deg, var(--tidal-bg-from) 0%, var(--tidal-bg-to) 100%)',
        fontFamily: 'var(--font-ui)',
        color: '#f1f5f9',
      }}
    >
      {/* Sidebar */}
      <div
        className="w-64 flex-shrink-0 border-r flex flex-col"
        style={{
          backgroundColor: 'var(--tidal-glass-bg)',
          borderColor: 'var(--tidal-glass-border)',
          backdropFilter: 'blur(16px)',
        }}
      >
        {/* Logo */}
        <div className="p-6 border-b" style={{ borderColor: 'var(--tidal-glass-border)' }}>
          <div className="flex items-center gap-3">
            <div
              className="w-10 h-10 rounded-full flex items-center justify-center"
              style={{
                background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
                boxShadow: '0 0 20px rgba(6, 182, 212, 0.4)',
              }}
            >
              <motion.div
                className="w-4 h-4 rounded-full bg-white"
                animate={{
                  scale: [1, 1.2, 1],
                  opacity: [0.7, 1, 0.7],
                }}
                transition={{
                  duration: 2,
                  repeat: Infinity,
                  ease: 'easeInOut',
                }}
              />
            </div>
            <div>
              <h1
                className="text-xl tracking-tight"
                style={{
                  background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                  backgroundClip: 'text',
                }}
              >
                TIDALLOCK
              </h1>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4">
          <div className="space-y-2">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeScreen === item.id;

              return (
                <motion.button
                  key={item.id}
                  onClick={() => setActiveScreen(item.id)}
                  className="w-full px-4 py-3 rounded-xl flex items-center gap-3 transition-all text-left relative overflow-hidden"
                  style={{
                    backgroundColor: isActive ? 'rgba(6, 182, 212, 0.1)' : 'transparent',
                    border: isActive
                      ? '1px solid #06b6d4'
                      : '1px solid transparent',
                    color: isActive ? '#06b6d4' : '#94a3b8',
                  }}
                  whileHover={{
                    backgroundColor: isActive
                      ? 'rgba(6, 182, 212, 0.15)'
                      : 'rgba(100, 116, 139, 0.1)',
                  }}
                  whileTap={{ scale: 0.98 }}
                >
                  {isActive && (
                    <motion.div
                      className="absolute inset-0 rounded-xl"
                      style={{
                        background:
                          'linear-gradient(90deg, rgba(6, 182, 212, 0) 0%, rgba(6, 182, 212, 0.05) 50%, rgba(6, 182, 212, 0) 100%)',
                      }}
                      animate={{
                        x: ['-100%', '100%'],
                      }}
                      transition={{
                        duration: 2,
                        repeat: Infinity,
                        ease: 'linear',
                      }}
                    />
                  )}
                  <Icon className="w-5 h-5 flex-shrink-0 relative z-10" />
                  <span className="relative z-10">{item.label}</span>
                  {isActive && (
                    <motion.div
                      className="ml-auto w-2 h-2 rounded-full relative z-10"
                      style={{
                        backgroundColor: '#06b6d4',
                        boxShadow: '0 0 8px #06b6d4',
                      }}
                      animate={{
                        scale: [1, 1.2, 1],
                        opacity: [0.7, 1, 0.7],
                      }}
                      transition={{
                        duration: 2,
                        repeat: Infinity,
                        ease: 'easeInOut',
                      }}
                    />
                  )}
                </motion.button>
              );
            })}
          </div>
        </nav>

        {/* Footer */}
        <div className="p-4 border-t" style={{ borderColor: 'var(--tidal-glass-border)' }}>
          <div className="text-xs text-center" style={{ color: '#64748b' }}>
            <div>TidalLock v1.0</div>
            <div className="mt-1 opacity-60">Enterprise AI Platform</div>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-hidden">
        <motion.div
          key={activeScreen}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
          transition={{ duration: 0.3 }}
          className="w-full h-full"
        >
          {activeScreen === 'home' && <HomeScreen onQuickAction={handleQuickAction} />}
          {activeScreen === 'tasks' && <TasksScreen initialPrompt={taskPrompt} onPromptHandled={() => setTaskPrompt('')} />}
          {activeScreen === 'dag' && <DAGScreen />}
          {activeScreen === 'intellivue' && <IntelliVueScreen />}
        </motion.div>
      </div>
    </div>
  );
}
