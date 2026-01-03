'use client';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import ServiceHeartbeat from '@/components/monitoring/ServiceHeartbeat';
import CacheStatistics from '@/components/monitoring/CacheStatistics';

export default function DashboardPage() {
  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold">لوحة المراقبة</h1>
          <p className="text-muted-foreground">مراقبة حالة النظام والأداء في الوقت الفعلي</p>
        </div>
        
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ServiceHeartbeat />
          <CacheStatistics />
        </div>
      </div>
    </DashboardLayout>
  );
}
