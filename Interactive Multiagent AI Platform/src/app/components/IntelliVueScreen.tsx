import { useState, useEffect, useRef } from 'react';
import { Power, Activity, AlertTriangle } from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

interface LogEntry {
  id: string;
  timestamp: string;
  level: 'INFO' | 'WARN' | 'CRITICAL' | 'NORMAL';
  message: string;
}

interface PatientVital {
  id: string;
  name: string;
  value: string;
  unit: string;
  status: 'normal' | 'warning' | 'critical';
  range: string;
}

export function IntelliVueScreen() {
  const [isConnected, setIsConnected] = useState(false);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [vitals, setVitals] = useState<PatientVital[]>([
    {
      id: '1',
      name: 'Heart Rate',
      value: '72',
      unit: 'bpm',
      status: 'normal',
      range: '60-100',
    },
    {
      id: '2',
      name: 'Blood Pressure',
      value: '120/80',
      unit: 'mmHg',
      status: 'normal',
      range: '90-140/60-90',
    },
    {
      id: '3',
      name: 'SpO2',
      value: '98',
      unit: '%',
      status: 'normal',
      range: '95-100',
    },
    {
      id: '4',
      name: 'Temperature',
      value: '36.8',
      unit: '°C',
      status: 'normal',
      range: '36.5-37.5',
    },
  ]);
  const logsEndRef = useRef<HTMLDivElement>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const scrollToBottom = () => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [logs]);

  const generateLog = (): LogEntry => {
    const levels: LogEntry['level'][] = ['INFO', 'NORMAL', 'WARN', 'CRITICAL'];
    const messages = [
      'ECG signal received',
      'Patient vitals updated',
      'Monitoring system check complete',
      'SpO2 sensor calibration successful',
      'Heart rate trend: stable',
      'Blood pressure measurement complete',
      'Alert: Irregular heartbeat detected',
      'Temperature reading nominal',
      'System diagnostics passed',
      'Data sync with central monitor',
    ];

    const level = levels[Math.floor(Math.random() * levels.length)];
    const message = messages[Math.floor(Math.random() * messages.length)];

    return {
      id: Date.now().toString() + Math.random(),
      timestamp: new Date().toLocaleTimeString(),
      level,
      message,
    };
  };

  const simulateVitalChange = () => {
    setVitals((prev) =>
      prev.map((vital) => {
        const rand = Math.random();
        if (rand < 0.7) return vital; // 70% chance no change

        let newValue = vital.value;
        let newStatus: 'normal' | 'warning' | 'critical' = 'normal';

        switch (vital.id) {
          case '1': // Heart Rate
            const hr = parseInt(vital.value) + (Math.random() > 0.5 ? 1 : -1) * Math.floor(Math.random() * 5);
            newValue = hr.toString();
            if (hr < 60 || hr > 100) newStatus = hr < 50 || hr > 120 ? 'critical' : 'warning';
            break;
          case '2': // Blood Pressure
            const [sys, dia] = vital.value.split('/').map(Number);
            const newSys = sys + (Math.random() > 0.5 ? 1 : -1) * Math.floor(Math.random() * 3);
            const newDia = dia + (Math.random() > 0.5 ? 1 : -1) * Math.floor(Math.random() * 2);
            newValue = `${newSys}/${newDia}`;
            if (newSys < 90 || newSys > 140 || newDia < 60 || newDia > 90) {
              newStatus = newSys < 80 || newSys > 160 ? 'critical' : 'warning';
            }
            break;
          case '3': // SpO2
            const spo2 = parseInt(vital.value) + (Math.random() > 0.5 ? 1 : -1);
            newValue = Math.min(100, Math.max(85, spo2)).toString();
            if (spo2 < 95) newStatus = spo2 < 90 ? 'critical' : 'warning';
            break;
          case '4': // Temperature
            const temp = parseFloat(vital.value) + (Math.random() > 0.5 ? 0.1 : -0.1);
            newValue = temp.toFixed(1);
            if (temp < 36.5 || temp > 37.5) {
              newStatus = temp < 36 || temp > 38 ? 'critical' : 'warning';
            }
            break;
        }

        return { ...vital, value: newValue, status: newStatus };
      })
    );
  };

  const toggleConnection = () => {
    if (isConnected) {
      // Disconnect
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      setIsConnected(false);
      setLogs((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          timestamp: new Date().toLocaleTimeString(),
          level: 'INFO',
          message: 'Disconnected from IntelliVue monitoring system',
        },
      ]);
    } else {
      // Connect
      setIsConnected(true);
      setLogs([
        {
          id: Date.now().toString(),
          timestamp: new Date().toLocaleTimeString(),
          level: 'INFO',
          message: 'Connected to IntelliVue monitoring system',
        },
      ]);

      // Simulate log streaming
      intervalRef.current = setInterval(() => {
        setLogs((prev) => {
          const newLogs = [...prev, generateLog()];
          return newLogs.slice(-50); // Keep only last 50 logs
        });
        simulateVitalChange();
      }, 1500);
    }
  };

  useEffect(() => {
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, []);

  const getLevelColor = (level: LogEntry['level']) => {
    switch (level) {
      case 'CRITICAL':
        return '#ef4444';
      case 'WARN':
        return '#f59e0b';
      case 'INFO':
        return '#06b6d4';
      default:
        return '#4ade80';
    }
  };

  const getVitalColor = (status: PatientVital['status']) => {
    switch (status) {
      case 'critical':
        return '#ef4444';
      case 'warning':
        return '#f59e0b';
      default:
        return '#4ade80';
    }
  };

  return (
    <div className="w-full h-full p-6 space-y-6">
      {/* Header with Connect Button */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl mb-1" style={{ color: '#06b6d4' }}>
            IntelliVue Clinical Sentinel
          </h2>
          <p className="text-sm" style={{ color: '#94a3b8' }}>Real-time ICU monitoring and telemetry</p>
        </div>
        <button
          onClick={toggleConnection}
          className={`px-6 py-3 rounded-xl flex items-center gap-3 transition-all ${
            isConnected ? 'animate-pulse' : ''
          }`}
          style={{
            background: isConnected
              ? 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)'
              : 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
            color: 'white',
            boxShadow: isConnected
              ? '0 0 20px rgba(239, 68, 68, 0.4)'
              : '0 0 20px rgba(6, 182, 212, 0.4)',
          }}
        >
          <Power className="w-5 h-5" />
          {isConnected ? 'Disconnect Network' : 'Connect Network'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[calc(100%-120px)]">
        {/* Live Logs Panel */}
        <div
          className="lg:col-span-2 rounded-2xl p-6 flex flex-col"
          style={{
            backgroundColor: 'var(--tidal-glass-bg)',
            border: '1px solid var(--tidal-glass-border)',
            backdropFilter: 'blur(12px)',
          }}
        >
          <div className="flex items-center gap-2 mb-4">
            <Activity className="w-5 h-5" style={{ color: '#06b6d4' }} />
            <h3 className="text-lg" style={{ color: '#f1f5f9' }}>Live Telemetry Stream</h3>
            {isConnected && (
              <div
                className="ml-auto w-2 h-2 rounded-full bg-green-400 animate-pulse"
                style={{ boxShadow: '0 0 8px rgba(74, 222, 128, 0.6)' }}
              />
            )}
          </div>

          <div
            className="flex-1 overflow-y-auto rounded-lg p-4 space-y-1"
            style={{
              backgroundColor: 'rgba(0, 0, 0, 0.3)',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              fontFamily: 'var(--font-mono)',
            }}
          >
            <AnimatePresence mode="popLayout">
              {logs.map((log) => (
                <motion.div
                  key={log.id}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0 }}
                  className="text-xs flex gap-3"
                >
                  <span style={{ color: '#94a3b8' }}>{log.timestamp}</span>
                  <span
                    className="font-semibold min-w-[80px]"
                    style={{ color: getLevelColor(log.level) }}
                  >
                    [{log.level}]
                  </span>
                  <span style={{ color: '#e2e8f0' }}>{log.message}</span>
                </motion.div>
              ))}
            </AnimatePresence>
            <div ref={logsEndRef} />
          </div>
        </div>

        {/* Patient Vitals Panel */}
        <div
          className="rounded-2xl p-6"
          style={{
            backgroundColor: 'var(--tidal-glass-bg)',
            border: '1px solid var(--tidal-glass-border)',
            backdropFilter: 'blur(12px)',
          }}
        >
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="w-5 h-5" style={{ color: '#06b6d4' }} />
            <h3 className="text-lg" style={{ color: '#f1f5f9' }}>Patient Vitals</h3>
          </div>

          <div className="space-y-4">
            {vitals.map((vital) => (
              <motion.div
                key={vital.id}
                className="p-4 rounded-xl"
                style={{
                  backgroundColor: 'rgba(0, 0, 0, 0.3)',
                  border: `2px solid ${getVitalColor(vital.status)}`,
                  boxShadow:
                    vital.status === 'critical'
                      ? `0 0 20px ${getVitalColor(vital.status)}40`
                      : 'none',
                }}
                animate={
                  vital.status === 'critical'
                    ? {
                        borderColor: [
                          getVitalColor(vital.status),
                          'transparent',
                          getVitalColor(vital.status),
                        ],
                      }
                    : {}
                }
                transition={{ duration: 1, repeat: Infinity }}
              >
                <div className="text-sm mb-1" style={{ color: '#cbd5e1' }}>{vital.name}</div>
                <div className="flex items-baseline gap-2 mb-1">
                  <span className="text-2xl" style={{ color: getVitalColor(vital.status) }}>
                    {vital.value}
                  </span>
                  <span className="text-sm" style={{ color: '#94a3b8' }}>{vital.unit}</span>
                </div>
                <div className="text-xs" style={{ color: '#94a3b8' }}>Range: {vital.range}</div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
