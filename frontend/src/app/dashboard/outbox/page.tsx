'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { OutboxEvent } from '@/types/api';
import { Search, RefreshCw, RotateCcw } from 'lucide-react';

export default function OutboxPage() {
  const [events, setEvents] = useState<OutboxEvent[]>([]);
  const [filteredEvents, setFilteredEvents] = useState<OutboxEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedEvent, setSelectedEvent] = useState<OutboxEvent | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchEvents = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getOutboxEvents();
      setEvents(data);
      setFilteredEvents(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل الأحداث');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  useEffect(() => {
    let filtered = events;
    if (searchTerm) {
      filtered = filtered.filter(event =>
        event.event_type?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        event.id?.toString().includes(searchTerm)
      );
    }
    if (statusFilter !== 'all') {
      filtered = filtered.filter(event => event.status === statusFilter);
    }
    setFilteredEvents(filtered);
  }, [searchTerm, statusFilter, events]);

  const handleRetry = async (event: OutboxEvent) => {
    try {
      await apiClient.retryOutboxEvent(event.id);
      await fetchEvents();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل إعادة المحاولة');
    }
  };

  const columns: Column<OutboxEvent>[] = [
    { key: 'id', label: 'المعرف' },
    { key: 'event_type', label: 'النوع', className: 'font-medium' },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs ${
          value === 'SENT' ? 'bg-green-500/20 text-green-500' :
          value === 'FAILED' ? 'bg-red-500/20 text-red-500' :
          value === 'PENDING' ? 'bg-yellow-500/20 text-yellow-500' :
          value === 'CLAIMED' ? 'bg-blue-500/20 text-blue-500' :
          'bg-gray-500/20 text-gray-500'
        }`}>
          {value === 'SENT' ? 'مُرسل' :
           value === 'FAILED' ? 'فشل' :
           value === 'PENDING' ? 'معلق' :
           value === 'CLAIMED' ? 'محجوز' : 'ميت'}
        </span>
      ),
    },
    { key: 'retry_count', label: 'المحاولات' },
    {
      key: 'created_at',
      label: 'التاريخ',
      render: (value) => new Date(value).toLocaleString('ar-SA', {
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
            <h1 className="text-3xl font-bold">إدارة Outbox</h1>
            <p className="text-muted-foreground">عرض وإدارة أحداث الرسائل المعلقة</p>
          </div>
          <button onClick={fetchEvents} className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2">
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
                placeholder="بحث..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary">
            <option value="all">جميع الحالات</option>
            <option value="PENDING">معلق</option>
            <option value="CLAIMED">محجوز</option>
            <option value="SENT">مُرسل</option>
            <option value="FAILED">فشل</option>
            <option value="DEAD_LETTER">ميت</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي</div>
            <div className="text-2xl font-bold">{events.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">معلق</div>
            <div className="text-2xl font-bold text-yellow-500">{events.filter(e => e.status === 'PENDING').length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مُرسل</div>
            <div className="text-2xl font-bold text-green-500">{events.filter(e => e.status === 'SENT').length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">فشل</div>
            <div className="text-2xl font-bold text-red-500">{events.filter(e => e.status === 'FAILED').length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">ميت</div>
            <div className="text-2xl font-bold text-gray-500">{events.filter(e => e.status === 'DEAD_LETTER').length}</div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredEvents}
          onView={(event) => { setSelectedEvent(event); setShowModal(true); }}
          onEdit={(event) => handleRetry(event)}
          emptyMessage="لا توجد أحداث"
        />
      </div>

      <Modal isOpen={showModal} onClose={() => setShowModal(false)} title="تفاصيل الحدث" size="lg">
        {selectedEvent && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <ModalField label="المعرف" value={selectedEvent.id} />
              <ModalField label="النوع" value={selectedEvent.event_type} />
              <ModalField label="الحالة" value={selectedEvent.status} />
              <ModalField label="المحاولات" value={`${selectedEvent.retry_count} / ${selectedEvent.max_retries}`} />
            </div>
            {selectedEvent.error_message && (
              <div>
                <div className="text-sm text-muted-foreground">رسالة الخطأ</div>
                <div className="bg-destructive/10 p-3 rounded-lg text-sm mt-1">{selectedEvent.error_message}</div>
              </div>
            )}
            <div>
              <div className="text-sm text-muted-foreground">البيانات</div>
              <pre className="bg-muted/30 p-3 rounded-lg text-sm mt-1 overflow-auto" dir="ltr">{JSON.stringify(selectedEvent.payload, null, 2)}</pre>
            </div>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
