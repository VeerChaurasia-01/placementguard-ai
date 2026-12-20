import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';

export const AnimatedNumber = ({ value = 0, duration = 650 }) => {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    const target = Number(value) || 0;
    const start = display;
    if (start === target) return;
    const startTime = performance.now();
    let frameId;

    const tick = (now) => {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(start + (target - start) * eased));
      if (progress < 1) {
        frameId = requestAnimationFrame(tick);
      }
    };
    frameId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value, duration]);

  return <span>{display}</span>;
};

export const StatCard = ({ label, value, icon: Icon, accent = 'navy', helper }) => {
  const accentMap = {
    navy: { bg: 'bg-slate-100', text: 'text-navy-900', num: 'text-navy-900' },
    blue: { bg: 'bg-brand-50', text: 'text-brand-600', num: 'text-navy-900' },
    green: { bg: 'bg-emerald-50', text: 'text-emerald-600', num: 'text-emerald-700' },
    red: { bg: 'bg-red-50', text: 'text-red-600', num: 'text-red-700' },
    amber: { bg: 'bg-amber-50', text: 'text-amber-600', num: 'text-amber-700' },
  };
  const colors = accentMap[accent] || accentMap.navy;

  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ duration: 0.16 }}
      className="pg-card p-5 flex flex-col justify-between gap-3"
    >
      <div className="flex items-start justify-between gap-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          {label}
        </span>
        {Icon && (
          <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${colors.bg} ${colors.text}`}>
            <Icon className="h-[18px] w-[18px]" />
          </span>
        )}
      </div>
      <div>
        <div className={`text-3xl font-bold tracking-tight ${colors.num}`}>
          <AnimatedNumber value={value} />
        </div>
        {helper && <p className="mt-1 text-xs text-slate-500">{helper}</p>}
      </div>
    </motion.div>
  );
};
