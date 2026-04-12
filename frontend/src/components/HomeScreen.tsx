import { motion } from 'motion/react';
import { FileText, Search, Mail } from 'lucide-react';

export function HomeScreen({ onQuickAction }: { onQuickAction?: (prompt: string) => void }) {
  const quickActions = [
    {
      title: "Analyze Document",
      desc: "Parse local PDF, Word, or Excel files explicitly.",
      icon: FileText,
      prompt: "Analyze the uploaded document and extract clinical findings.",
      color: "#06b6d4"
    },
    {
      title: "Deep Research",
      desc: "Cross-reference MAUDE and PubMed databases.",
      icon: Search,
      prompt: "Research the current FDA database trends and clinical signals for pacing leads.",
      color: "#3b82f6"
    },
    {
      title: "Generate Report",
      desc: "Synthesize findings into an official PDF/Word memo.",
      icon: Mail,
      prompt: "Generate a comprehensive status report summarizing our recent findings.",
      color: "#8b5cf6"
    }
  ];

  return (
    <div className="relative w-full h-full flex items-center justify-center overflow-hidden">
      {/* Animated Background Gradient */}
      <div className="absolute inset-0">
        <motion.div
          className="absolute inset-0 opacity-30"
          animate={{
            background: [
              'radial-gradient(circle at 20% 50%, rgba(6, 182, 212, 0.15) 0%, transparent 50%)',
              'radial-gradient(circle at 80% 50%, rgba(59, 130, 246, 0.15) 0%, transparent 50%)',
              'radial-gradient(circle at 50% 80%, rgba(6, 182, 212, 0.15) 0%, transparent 50%)',
              'radial-gradient(circle at 20% 50%, rgba(6, 182, 212, 0.15) 0%, transparent 50%)',
            ],
          }}
          transition={{
            duration: 10,
            repeat: Infinity,
            ease: 'linear',
          }}
        />
      </div>

      {/* Content */}
      <div className="relative z-10 w-full max-w-4xl px-8 flex flex-col items-center">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="text-center mb-16"
        >
          <h1
            className="mb-4"
            style={{
              fontSize: '4rem',
              fontWeight: 700,
              background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              backgroundClip: 'text',
              letterSpacing: '-0.02em',
            }}
          >
            Welcome to TidalLock
          </h1>
          <motion.p
            className="text-xl"
            style={{ color: '#94a3b8' }}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.8, delay: 0.2 }}
          >
            Capabilities exposed. Select an explicit objective.
          </motion.p>
        </motion.div>

        {/* Quick Actions Grid */}
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.4 }}
          className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full"
        >
          {quickActions.map((action, idx) => {
            const Icon = action.icon;
            return (
              <motion.button
                key={idx}
                whileHover={{ scale: 1.02, translateY: -5 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => onQuickAction && onQuickAction(action.prompt)}
                className="p-6 rounded-2xl text-left border flex flex-col gap-4 relative overflow-hidden group"
                style={{
                  backgroundColor: 'var(--tidal-glass-bg)',
                  borderColor: 'var(--tidal-glass-border)',
                  backdropFilter: 'blur(12px)',
                }}
              >
                <div 
                  className="absolute inset-0 opacity-0 group-hover:opacity-10 transition-opacity duration-300"
                  style={{ backgroundColor: action.color }}
                />
                <div 
                  className="w-12 h-12 rounded-xl flex items-center justify-center relative z-10"
                  style={{ backgroundColor: `${action.color}20`, color: action.color }}
                >
                  <Icon className="w-6 h-6" />
                </div>
                <div className="relative z-10">
                  <h3 className="text-lg font-semibold mb-2" style={{ color: '#f1f5f9' }}>{action.title}</h3>
                  <p className="text-sm" style={{ color: '#94a3b8' }}>{action.desc}</p>
                </div>
              </motion.button>
            )
          })}
        </motion.div>

        {/* Subtle Glow Effect */}
        <motion.div
          className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] rounded-full pointer-events-none -z-10"
          style={{
            background: 'radial-gradient(circle, rgba(6, 182, 212, 0.1) 0%, transparent 70%)',
            filter: 'blur(40px)',
          }}
          animate={{
            scale: [1, 1.2, 1],
            opacity: [0.3, 0.5, 0.3],
          }}
          transition={{
            duration: 4,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />
      </div>
    </div>
  );
}
