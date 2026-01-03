'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { Signal } from '@/types/api';
import { Search, Filter, RefreshCw, TrendingUp, TrendingDown, CheckCircle, XCircle, Clock } from 'lucide-react';

export default function SignalsPage() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [filteredSignals, setFilteredSignals] = useState<Signal[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedSignal, setSelectedSignal] = useState<Signal | null>(null);
  const [showModal, setShowModal] = useState(false);

  // Fetch signals
  const fetchSignals = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getSignals();
      setSignals(data);
      setFilteredSignals(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل الإشارات');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSignals();
  }, []);

  // Filter signals
  useEffect(() => {
    let filtered = signals;

    if (searchTerm) {
      filtered = filtered.filter(signal =>
        signal.symbol?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        signal.trader_id?.toString().includes(searchTerm)
      );
    }

    if (typeFilter !== 'all') {
      filtered = filtered.filter(signal => signal.signal_type === typeFilter);
    }

    if (statusFilter !== 'all') {
      filtered = filtered.filter(signal => signal.status === statusFilter);
    }

    setFilteredSignals(filtered);
  }, [searchTerm, typeFilter, statusFilter, signals]);

  // Define table columns
  const columns: Column<Signal>[] = [
    {
      key: 'id',
      label: 'المعرف',
    },
    {
      key: 'symbol',
      label: 'الرمز',
      className: 'font-medium',
    },
    {
      key: 'signal_type',
      label: 'النوع',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs ${
          value === 'OPEN' ? 'bg-blue-500/20 text-blue-500' :
          value === 'SCALE_IN' ? 'bg-purple-500/20 text-purple-500' :
          'bg-gray-500/20 text-gray-500'
        }`}>
          {value === 'OPEN' ? 'فتح' : value === 'SCALE_IN' ? 'زيادة' : 'إغلاق'}
        </span>
      ),
    },
    {
      key: 'side',
      label: 'الاتجاه',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          value === 'LONG' ? 'text-green-500' : 'text-red-500'
        }`}>
          {value === 'LONG' ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
          {value === 'LONG' ? 'شراء' : 'بيع'}
        </span>
      ),
    },
    {
      key: 'entry_price',
      label: 'سعر الدخول',
      render: (value) => `$${value?.toFixed(2)}`,
    },
    {
      key: 'quantity',
      label: 'الكمية',
      render: (value) => value?.toFixed(4),
    },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          value === 'APPROVED' ? 'text-green-500' :
          value === 'REJECTED' ? 'text-red-500' :
          value === 'PENDING' ? 'text-yellow-500' :
          'text-gray-500'
        }`}>
          {value === 'APPROVED' ? <CheckCircle className="w-4 h-4" /> :
           value === 'REJECTED' ? <XCircle className="w-4 h-4" /> :
           value === 'PENDING' ? <Clock className="w-4 h-4" /> :
           <Clock className="w-4 h-4" />}
          {value === 'APPROVED' ? 'موافق' :
           value === 'REJECTED' ? 'مرفوض' :
           value === 'PENDING' ? 'معلق' : 'مُرسل'}
        </span>
      ),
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
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">إدارة الإشارات</h1>
            <p className="text-muted-foreground">عرض وإدارة إشارات التداول من النخبة</p>
          </div>
          <button
            onClick={fetchSignals}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            تحديث
          </button>
        </div>

        {error && (
          <div className="p-4 bg-destructive/10 text-destructive rounded-lg">
            {error}
          </div>
        )}

        {/* Filters */}
        <div className="flex gap-4 flex-wrap">
          <div className="flex-1 min-w-[300px]">
            <div className="relative">
              <Search className="absolute right-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-5 h-5" />
              <input
                type="text"
                placeholder="بحث بالرمز أو معرف المتداول..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-muted-foreground" />
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="all">جميع الأنواع</option>
              <option value="OPEN">فتح</option>
              <option value="SCALE_IN">زيادة</option>
              <option value="CLOSE">إغلاق</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="all">جميع الحالات</option>
              <option value="PENDING">معلق</option>
              <option value="APPROVED">موافق</option>
              <option value="REJECTED">مرفوض</option>
              <option value="SENT">مُرسل</option>
            </select>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي الإشارات</div>
            <div className="text-2xl font-bold">{signals.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">معلق</div>
            <div className="text-2xl font-bold text-yellow-500">
              {signals.filter(s => s.status === 'PENDING').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">موافق</div>
            <div className="text-2xl font-bold text-green-500">
              {signals.filter(s => s.status === 'APPROVED').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مرفوض</div>
            <div className="text-2xl font-bold text-red-500">
              {signals.filter(s => s.status === 'REJECTED').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مُرسل</div>
            <div className="text-2xl font-bold text-blue-500">
              {signals.filter(s => s.status === 'SENT').length}
            </div>
          </div>
        </div>

        {/* Signals Table */}
        <DataTable
          columns={columns}
          data={filteredSignals}
          onView={(signal) => {
            setSelectedSignal(signal);
            setShowModal(true);
          }}
          emptyMessage="لا توجد إشارات"
        />
      </div>

      {/* Signal Details Modal */}
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title="تفاصيل الإشارة"
        size="lg"
      >
        {selectedSignal && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedSignal.id} />
                <ModalField label="الرمز" value={selectedSignal.symbol} />
                <ModalField label="معرف المتداول" value={selectedSignal.trader_id} />
                <ModalField
                  label="النوع"
                  value={
                    selectedSignal.signal_type === 'OPEN' ? 'فتح' :
                    selectedSignal.signal_type === 'SCALE_IN' ? 'زيادة' : 'إغلاق'
                  }
                />
                <ModalField
                  label="الاتجاه"
                  value={
                    <span className={selectedSignal.side === 'LONG' ? 'text-green-500' : 'text-red-500'}>
                      {selectedSignal.side === 'LONG' ? 'شراء (LONG)' : 'بيع (SHORT)'}
                    </span>
                  }
                />
                <ModalField label="الحالة" value={selectedSignal.status} />
              </div>
            </ModalSection>

            <ModalSection title="تفاصيل الصفقة">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="سعر الدخول" value={`$${selectedSignal.entry_price?.toFixed(2)}`} />
                <ModalField label="الكمية" value={selectedSignal.quantity?.toFixed(4)} />
                <ModalField label="الرافعة المالية" value={`${selectedSignal.leverage}x`} />
                <ModalField label="نسبة المخاطرة" value={`${selectedSignal.risk_percentage?.toFixed(2)}%`} />
              </div>
            </ModalSection>

            {selectedSignal.ai_decision_id && (
              <ModalSection title="قرار الذكاء الاصطناعي">
                <div className="grid grid-cols-2 gap-4">
                  <ModalField label="معرف القرار" value={selectedSignal.ai_decision_id} />
                  <ModalField
                    label="درجة الثقة"
                    value={`${(selectedSignal.confidence_score || 0) * 100}%`}
                  />
                </div>
              </ModalSection>
            )}

            <ModalSection title="التواريخ">
              <div className="grid grid-cols-2 gap-4">
                <ModalField
                  label="تاريخ الإنشاء"
                  value={new Date(selectedSignal.created_at).toLocaleString('ar-SA')}
                />
                <ModalField
                  label="آخر تحديث"
                  value={new Date(selectedSignal.updated_at).toLocaleString('ar-SA')}
                />
              </div>
            </ModalSection>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
