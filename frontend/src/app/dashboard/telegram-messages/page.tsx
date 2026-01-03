'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { TelegramMessage } from '@/types/api';
import { Search, RefreshCw, MessageSquare, CheckCircle, XCircle } from 'lucide-react';

export default function TelegramMessagesPage() {
  const [messages, setMessages] = useState<TelegramMessage[]>([]);
  const [filteredMessages, setFilteredMessages] = useState<TelegramMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedMessage, setSelectedMessage] = useState<TelegramMessage | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchMessages = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getTelegramMessages();
      setMessages(data);
      setFilteredMessages(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل الرسائل');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMessages();
  }, []);

  useEffect(() => {
    let filtered = messages;
    if (searchTerm) {
      filtered = filtered.filter(message =>
        message.chat_id?.includes(searchTerm) ||
        message.message_id?.includes(searchTerm) ||
        message.content?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    if (statusFilter !== 'all') {
      filtered = filtered.filter(message => message.status === statusFilter);
    }
    setFilteredMessages(filtered);
  }, [searchTerm, statusFilter, messages]);

  const columns: Column<TelegramMessage>[] = [
    { key: 'id', label: 'المعرف' },
    {
      key: 'message_id',
      label: 'معرف الرسالة',
      className: 'font-medium font-mono text-xs',
    },
    {
      key: 'chat_id',
      label: 'معرف المحادثة',
      className: 'font-mono text-xs',
    },
    {
      key: 'thread_id',
      label: 'معرف الموضوع',
      render: (value) => value ? <span className="font-mono text-xs">{value}</span> : <span className="text-muted-foreground">-</span>,
    },
    {
      key: 'content',
      label: 'المحتوى',
      render: (value) => (
        <span className="text-sm truncate max-w-xs block" title={value}>
          {value?.substring(0, 50)}...
        </span>
      ),
    },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          value === 'SENT' ? 'text-green-500' : 'text-red-500'
        }`}>
          {value === 'SENT' ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
          {value === 'SENT' ? 'مُرسل' : 'فشل'}
        </span>
      ),
    },
    {
      key: 'sent_at',
      label: 'تاريخ الإرسال',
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
            <h1 className="text-3xl font-bold">رسائل Telegram</h1>
            <p className="text-muted-foreground">عرض جميع الرسائل المرسلة عبر Telegram Bot</p>
          </div>
          <button
            onClick={fetchMessages}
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
                placeholder="بحث بمعرف الرسالة أو المحتوى..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="all">جميع الحالات</option>
            <option value="SENT">مُرسل</option>
            <option value="FAILED">فشل</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي الرسائل</div>
            <div className="text-2xl font-bold">{messages.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مُرسل</div>
            <div className="text-2xl font-bold text-green-500">
              {messages.filter(m => m.status === 'SENT').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">فشل</div>
            <div className="text-2xl font-bold text-red-500">
              {messages.filter(m => m.status === 'FAILED').length}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredMessages}
          onView={(message) => {
            setSelectedMessage(message);
            setShowModal(true);
          }}
          emptyMessage="لا توجد رسائل"
        />
      </div>

      <Modal isOpen={showModal} onClose={() => setShowModal(false)} title="تفاصيل الرسالة" size="lg">
        {selectedMessage && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedMessage.id} />
                <ModalField
                  label="معرف الرسالة"
                  value={<span className="font-mono text-sm">{selectedMessage.message_id}</span>}
                />
                <ModalField
                  label="معرف المحادثة"
                  value={<span className="font-mono text-sm">{selectedMessage.chat_id}</span>}
                />
                <ModalField
                  label="معرف الموضوع"
                  value={
                    selectedMessage.thread_id ? (
                      <span className="font-mono text-sm">{selectedMessage.thread_id}</span>
                    ) : (
                      <span className="text-muted-foreground">غير متوفر</span>
                    )
                  }
                />
                <ModalField
                  label="الحالة"
                  value={
                    <span className={selectedMessage.status === 'SENT' ? 'text-green-500' : 'text-red-500'}>
                      {selectedMessage.status === 'SENT' ? 'مُرسل' : 'فشل'}
                    </span>
                  }
                />
                <ModalField
                  label="تاريخ الإرسال"
                  value={new Date(selectedMessage.sent_at).toLocaleString('ar-SA')}
                />
              </div>
            </ModalSection>

            <ModalSection title="محتوى الرسالة">
              <div className="bg-muted/30 p-4 rounded-lg">
                <pre className="text-sm whitespace-pre-wrap">{selectedMessage.content}</pre>
              </div>
            </ModalSection>

            {selectedMessage.error_message && (
              <ModalSection title="رسالة الخطأ">
                <div className="bg-destructive/10 p-4 rounded-lg">
                  <p className="text-sm text-destructive">{selectedMessage.error_message}</p>
                </div>
              </ModalSection>
            )}
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
