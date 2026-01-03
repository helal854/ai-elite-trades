'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { Trader } from '@/types/api';
import { Search, Filter, RefreshCw, TrendingUp, TrendingDown } from 'lucide-react';

export default function TradersPage() {
  const [traders, setTraders] = useState<Trader[]>([]);
  const [filteredTraders, setFilteredTraders] = useState<Trader[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedTrader, setSelectedTrader] = useState<Trader | null>(null);
  const [showModal, setShowModal] = useState(false);

  // Fetch traders
  const fetchTraders = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getTraders();
      setTraders(data);
      setFilteredTraders(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل المتداولين');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTraders();
  }, []);

  // Filter traders
  useEffect(() => {
    let filtered = traders;

    if (searchTerm) {
      filtered = filtered.filter(trader =>
        trader.nickname?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        trader.trader_id?.toString().includes(searchTerm)
      );
    }

    if (statusFilter !== 'all') {
      filtered = filtered.filter(trader => trader.status === statusFilter);
    }

    setFilteredTraders(filtered);
  }, [searchTerm, statusFilter, traders]);

  // Delete trader
  const handleDelete = async (trader: Trader) => {
    if (!confirm('هل أنت متأكد من حذف هذا المتداول؟')) return;

    try {
      await apiClient.deleteTrader(trader.id);
      await fetchTraders();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل حذف المتداول');
    }
  };

  // Define table columns
  const columns: Column<Trader>[] = [
    {
      key: 'trader_id',
      label: 'المعرف',
    },
    {
      key: 'nickname',
      label: 'الاسم المستعار',
      render: (value) => value || 'غير متوفر',
      className: 'font-medium',
    },
    {
      key: 'rank',
      label: 'الرتبة',
      render: (value) => `#${value || 'N/A'}`,
    },
    {
      key: 'roi',
      label: 'العائد (ROI)',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          (value || 0) >= 0 ? 'text-green-500' : 'text-red-500'
        }`}>
          {(value || 0) >= 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
          {value?.toFixed(2)}%
        </span>
      ),
    },
    {
      key: 'win_rate',
      label: 'معدل الربح',
      render: (value) => `${value?.toFixed(2)}%`,
    },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs ${
          value === 'ACTIVE' ? 'bg-green-500/20 text-green-500' :
          value === 'INACTIVE' ? 'bg-red-500/20 text-red-500' :
          'bg-yellow-500/20 text-yellow-500'
        }`}>
          {value === 'ACTIVE' ? 'نشط' :
           value === 'INACTIVE' ? 'غير نشط' : 'مراقبة'}
        </span>
      ),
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
            <h1 className="text-3xl font-bold">المتداولون النخبة</h1>
            <p className="text-muted-foreground">إدارة المتداولين من RapidAPI Binance Futures Leaderboard</p>
          </div>
          <button
            onClick={fetchTraders}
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
                placeholder="بحث بالاسم أو المعرف..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-muted-foreground" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="all">جميع الحالات</option>
              <option value="ACTIVE">نشط</option>
              <option value="INACTIVE">غير نشط</option>
              <option value="MONITORING">تحت المراقبة</option>
            </select>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي المتداولين</div>
            <div className="text-2xl font-bold">{traders.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">نشط</div>
            <div className="text-2xl font-bold text-green-500">
              {traders.filter(t => t.status === 'ACTIVE').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">غير نشط</div>
            <div className="text-2xl font-bold text-red-500">
              {traders.filter(t => t.status === 'INACTIVE').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">تحت المراقبة</div>
            <div className="text-2xl font-bold text-yellow-500">
              {traders.filter(t => t.status === 'MONITORING').length}
            </div>
          </div>
        </div>

        {/* Traders Table - Using Reusable Component */}
        <DataTable
          columns={columns}
          data={filteredTraders}
          onView={(trader) => {
            setSelectedTrader(trader);
            setShowModal(true);
          }}
          onDelete={handleDelete}
          emptyMessage="لا توجد بيانات"
        />
      </div>

      {/* Trader Details Modal - Using Reusable Component */}
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title="تفاصيل المتداول"
        size="lg"
      >
        {selectedTrader && (
          <div className="grid grid-cols-2 gap-4">
            <ModalField label="المعرف" value={selectedTrader.trader_id} />
            <ModalField label="الاسم المستعار" value={selectedTrader.nickname || 'غير متوفر'} />
            <ModalField label="الرتبة" value={`#${selectedTrader.rank || 'N/A'}`} />
            <ModalField label="الحالة" value={selectedTrader.status} />
            <ModalField
              label="العائد (ROI)"
              value={
                <span className={`${(selectedTrader.roi || 0) >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                  {selectedTrader.roi?.toFixed(2)}%
                </span>
              }
            />
            <ModalField label="معدل الربح" value={`${selectedTrader.win_rate?.toFixed(2)}%`} />
            <ModalField
              label="PnL"
              value={
                <span className={`${(selectedTrader.pnl || 0) >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                  ${selectedTrader.pnl?.toFixed(2)}
                </span>
              }
            />
            <ModalField label="عدد الصفقات" value={selectedTrader.trade_count || 0} />
            <ModalField
              label="تاريخ الإنشاء"
              value={new Date(selectedTrader.created_at).toLocaleString('ar-SA')}
              className="col-span-2"
            />
            <ModalField
              label="آخر تحديث"
              value={new Date(selectedTrader.updated_at).toLocaleString('ar-SA')}
              className="col-span-2"
            />
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
