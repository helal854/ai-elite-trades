'use client';
import { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api';
import { CacheStatistic } from '@/types';
import { formatPercentage, formatBytes } from '@/lib/utils';
import { Database, TrendingUp } from 'lucide-react';

export default function CacheStatistics() {
  const [stats, setStats] = useState<CacheStatistic | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const data = await apiClient.getCacheStats();
      setStats(data);
    } catch (error) {
      console.error('Failed to fetch cache stats:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="animate-pulse bg-card rounded-lg p-6 h-64"></div>;
  }

  if (!stats) return null;

  return (
    <div className="bg-card rounded-lg p-6 border border-border">
      <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
        <Database className="w-5 h-5" />
        إحصائيات التخزين المؤقت
      </h3>
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-background rounded-lg p-4">
          <p className="text-sm text-muted-foreground mb-1">معدل الإصابة</p>
          <p className="text-2xl font-bold text-primary">{formatPercentage(stats.hit_rate)}</p>
        </div>
        <div className="bg-background rounded-lg p-4">
          <p className="text-sm text-muted-foreground mb-1">الذاكرة المستخدمة</p>
          <p className="text-2xl font-bold">{formatBytes(stats.memory_used_mb * 1024 * 1024)}</p>
        </div>
        <div className="bg-background rounded-lg p-4">
          <p className="text-sm text-muted-foreground mb-1">الإصابات</p>
          <p className="text-2xl font-bold text-green-500">{stats.hits.toLocaleString()}</p>
        </div>
        <div className="bg-background rounded-lg p-4">
          <p className="text-sm text-muted-foreground mb-1">الإخفاقات</p>
          <p className="text-2xl font-bold text-red-500">{stats.misses.toLocaleString()}</p>
        </div>
      </div>
    </div>
  );
}
