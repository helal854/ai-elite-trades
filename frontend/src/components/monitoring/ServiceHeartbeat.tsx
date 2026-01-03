'use client';
import { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api';
import { ServiceHeartbeat as HeartbeatType } from '@/types';
import { formatDate } from '@/lib/utils';
import { Activity, AlertCircle, CheckCircle2 } from 'lucide-react';

export default function ServiceHeartbeat() {
  const [heartbeats, setHeartbeats] = useState<HeartbeatType[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchHeartbeats();
    const interval = setInterval(fetchHeartbeats, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchHeartbeats = async () => {
    try {
      const data = await apiClient.getHeartbeats();
      setHeartbeats(data);
    } catch (error) {
      console.error('Failed to fetch heartbeats:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'HEALTHY': return <CheckCircle2 className="w-5 h-5 text-green-500" />;
      case 'DEGRADED': return <AlertCircle className="w-5 h-5 text-yellow-500" />;
      case 'DOWN': return <AlertCircle className="w-5 h-5 text-red-500" />;
      default: return <Activity className="w-5 h-5" />;
    }
  };

  if (loading) {
    return <div className="animate-pulse bg-card rounded-lg p-6 h-64"></div>;
  }

  return (
    <div className="bg-card rounded-lg p-6 border border-border">
      <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
        <Activity className="w-5 h-5" />
        حالة الخدمات
      </h3>
      <div className="space-y-3">
        {heartbeats.map((hb) => (
          <div key={hb.id} className="flex items-center justify-between p-3 bg-background rounded-lg">
            <div className="flex items-center gap-3">
              {getStatusIcon(hb.status)}
              <div>
                <p className="font-medium">{hb.service_name}</p>
                <p className="text-xs text-muted-foreground">{formatDate(hb.last_seen)}</p>
              </div>
            </div>
            <span className={`px-3 py-1 rounded-full text-xs font-medium ${
              hb.status === 'HEALTHY' ? 'bg-green-500/10 text-green-500' :
              hb.status === 'DEGRADED' ? 'bg-yellow-500/10 text-yellow-500' :
              'bg-red-500/10 text-red-500'
            }`}>
              {hb.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
