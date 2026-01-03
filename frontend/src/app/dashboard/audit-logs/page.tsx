'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { AuditLog } from '@/types/api';
import { Search, RefreshCw, FileText, Filter } from 'lucide-react';

export default function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [filteredLogs, setFilteredLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [actionFilter, setActionFilter] = useState<string>('all');
  const [resourceFilter, setResourceFilter] = useState<string>('all');
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchLogs = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getAuditLogs();
      setLogs(data);
      setFilteredLogs(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل سجلات التدقيق');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  useEffect(() => {
    let filtered = logs;
    
    if (searchTerm) {
      filtered = filtered.filter(log =>
        log.admin_username?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        log.action?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        log.resource_id?.includes(searchTerm)
      );
    }

    if (actionFilter !== 'all') {
      filtered = filtered.filter(log => log.action === actionFilter);
    }

    if (resourceFilter !== 'all') {
      filtered = filtered.filter(log => log.resource_type === resourceFilter);
    }

    setFilteredLogs(filtered);
  }, [searchTerm, actionFilter, resourceFilter, logs]);

  // Get unique actions and resources for filters
  const uniqueActions = Array.from(new Set(logs.map(log => log.action)));
  const uniqueResources = Array.from(new Set(logs.map(log => log.resource_type)));

  const columns: Column<AuditLog>[] = [
    { key: 'id', label: 'المعرف' },
    {
      key: 'admin_username',
      label: 'المسؤول',
      className: 'font-medium',
    },
    {
      key: 'action',
      label: 'الإجراء',
      render: (value) => (
        <span className={`px-2 py-1 rounded text-xs ${
          value.includes('CREATE') ? 'bg-green-500/20 text-green-500' :
          value.includes('UPDATE') ? 'bg-blue-500/20 text-blue-500' :
          value.includes('DELETE') ? 'bg-red-500/20 text-red-500' :
          'bg-gray-500/20 text-gray-500'
        }`}>
          {value}
        </span>
      ),
    },
    {
      key: 'resource_type',
      label: 'نوع المورد',
      render: (value) => <span className="text-sm">{value}</span>,
    },
    {
      key: 'resource_id',
      label: 'معرف المورد',
      render: (value) => value ? <span className="font-mono text-xs">{value}</span> : <span className="text-muted-foreground">-</span>,
    },
    {
      key: 'ip_address',
      label: 'IP',
      render: (value) => value ? <span className="font-mono text-xs">{value}</span> : <span className="text-muted-foreground">-</span>,
    },
    {
      key: 'created_at',
      label: 'التاريخ',
      render: (value) => new Date(value).toLocaleString('ar-SA', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }),
    },
  ];

  if (loading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center h-64">
          <RefreshCw className="w-8 h-8 animate-spin text-primary" />
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">سجلات التدقيق</h1>
            <p className="text-muted-foreground">عرض جميع إجراءات المسؤولين في النظام</p>
          </div>
          <button
            onClick={fetchLogs}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            تحديث
          </button>
        </div>

        {error && <div className="p-4 bg-destructive/10 text-destructive rounded-lg">{error}</div>}

        <div className="flex gap-4 flex-wrap">
          <div className="flex-1 min-w-[300px]">
            <div className="relative">
              <Search className="absolute right-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-5 h-5" />
              <input
                type="text"
                placeholder="بحث بالمسؤول أو الإجراء أو معرف المورد..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-muted-foreground" />
            <select
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="all">جميع الإجراءات</option>
              {uniqueActions.map(action => (
                <option key={action} value={action}>{action}</option>
              ))}
            </select>

            <select
              value={resourceFilter}
              onChange={(e) => setResourceFilter(e.target.value)}
              className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="all">جميع الموارد</option>
              {uniqueResources.map(resource => (
                <option key={resource} value={resource}>{resource}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي السجلات</div>
            <div className="text-2xl font-bold">{logs.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إنشاء</div>
            <div className="text-2xl font-bold text-green-500">
              {logs.filter(l => l.action.includes('CREATE')).length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">تحديث</div>
            <div className="text-2xl font-bold text-blue-500">
              {logs.filter(l => l.action.includes('UPDATE')).length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">حذف</div>
            <div className="text-2xl font-bold text-red-500">
              {logs.filter(l => l.action.includes('DELETE')).length}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredLogs}
          onView={(log) => {
            setSelectedLog(log);
            setShowModal(true);
          }}
          emptyMessage="لا توجد سجلات"
        />
      </div>

      <Modal isOpen={showModal} onClose={() => setShowModal(false)} title="تفاصيل السجل" size="lg">
        {selectedLog && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedLog.id} />
                <ModalField label="المسؤول" value={selectedLog.admin_username} />
                <ModalField label="معرف المسؤول" value={selectedLog.admin_id} />
                <ModalField label="الإجراء" value={selectedLog.action} />
                <ModalField label="نوع المورد" value={selectedLog.resource_type} />
                <ModalField
                  label="معرف المورد"
                  value={selectedLog.resource_id || 'غير متوفر'}
                />
                <ModalField
                  label="عنوان IP"
                  value={selectedLog.ip_address ? (
                    <span className="font-mono">{selectedLog.ip_address}</span>
                  ) : 'غير متوفر'}
                />
                <ModalField
                  label="التاريخ"
                  value={new Date(selectedLog.created_at).toLocaleString('ar-SA')}
                />
              </div>
            </ModalSection>

            {selectedLog.details && (
              <ModalSection title="التفاصيل">
                <div className="bg-muted/30 p-4 rounded-lg">
                  <pre className="text-sm overflow-auto" dir="ltr">
                    {JSON.stringify(selectedLog.details, null, 2)}
                  </pre>
                </div>
              </ModalSection>
            )}
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
