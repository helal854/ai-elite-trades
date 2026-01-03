'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import { apiClient } from '@/lib/api';
import { Trader } from '@/types/api';
import { Search, Filter, Eye, Trash2, RefreshCw, TrendingUp, TrendingDown } from 'lucide-react';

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

    // Search filter
    if (searchTerm) {
      filtered = filtered.filter(trader =>
        trader.nickname?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        trader.trader_id?.toString().includes(searchTerm)
      );
    }

    // Status filter
    if (statusFilter !== 'all') {
      filtered = filtered.filter(trader => trader.status === statusFilter);
    }

    setFilteredTraders(filtered);
  }, [searchTerm, statusFilter, traders]);

  // Delete trader
  const handleDelete = async (id: number) => {
    if (!confirm('هل أنت متأكد من حذف هذا المتداول؟')) return;

    try {
      await apiClient.deleteTrader(id);
      await fetchTraders();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل حذف المتداول');
    }
  };

  // View trader details
  const handleView = (trader: Trader) => {
    setSelectedTrader(trader);
    setShowModal(true);
  };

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
          {/* Search */}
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

          {/* Status Filter */}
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

        {/* Traders Table */}
        <div className="bg-card border border-border rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-muted/50">
                <tr>
                  <th className="px-4 py-3 text-right text-sm font-medium">المعرف</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">الاسم المستعار</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">الرتبة</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">العائد (ROI)</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">معدل الربح</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">الحالة</th>
                  <th className="px-4 py-3 text-right text-sm font-medium">الإجراءات</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredTraders.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-muted-foreground">
                      لا توجد بيانات
                    </td>
                  </tr>
                ) : (
                  filteredTraders.map((trader) => (
                    <tr key={trader.id} className="hover:bg-muted/30 transition-colors">
                      <td className="px-4 py-3 text-sm">{trader.trader_id}</td>
                      <td className="px-4 py-3 text-sm font-medium">{trader.nickname || 'غير متوفر'}</td>
                      <td className="px-4 py-3 text-sm">#{trader.rank || 'N/A'}</td>
                      <td className="px-4 py-3 text-sm">
                        <span className={`flex items-center gap-1 ${
                          (trader.roi || 0) >= 0 ? 'text-green-500' : 'text-red-500'
                        }`}>
                          {(trader.roi || 0) >= 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                          {trader.roi?.toFixed(2)}%
                        </span>
                      </td>
                      <td className="px-4 py-3 text-sm">{trader.win_rate?.toFixed(2)}%</td>
                      <td className="px-4 py-3 text-sm">
                        <span className={`px-2 py-1 rounded-full text-xs ${
                          trader.status === 'ACTIVE' ? 'bg-green-500/20 text-green-500' :
                          trader.status === 'INACTIVE' ? 'bg-red-500/20 text-red-500' :
                          'bg-yellow-500/20 text-yellow-500'
                        }`}>
                          {trader.status === 'ACTIVE' ? 'نشط' :
                           trader.status === 'INACTIVE' ? 'غير نشط' : 'مراقبة'}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-sm">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => handleView(trader)}
                            className="p-2 hover:bg-muted rounded-lg transition-colors"
                            title="عرض التفاصيل"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(trader.id)}
                            className="p-2 hover:bg-destructive/20 text-destructive rounded-lg transition-colors"
                            title="حذف"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Trader Details Modal */}
      {showModal && selectedTrader && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-card border border-border rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-border flex items-center justify-between">
              <h2 className="text-2xl font-bold">تفاصيل المتداول</h2>
              <button
                onClick={() => setShowModal(false)}
                className="text-muted-foreground hover:text-foreground"
              >
                ✕
              </button>
            </div>
            <div className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-sm text-muted-foreground">المعرف</div>
                  <div className="font-medium">{selectedTrader.trader_id}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">الاسم المستعار</div>
                  <div className="font-medium">{selectedTrader.nickname || 'غير متوفر'}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">الرتبة</div>
                  <div className="font-medium">#{selectedTrader.rank || 'N/A'}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">الحالة</div>
                  <div className="font-medium">{selectedTrader.status}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">العائد (ROI)</div>
                  <div className={`font-medium ${(selectedTrader.roi || 0) >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                    {selectedTrader.roi?.toFixed(2)}%
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">معدل الربح</div>
                  <div className="font-medium">{selectedTrader.win_rate?.toFixed(2)}%</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">PnL</div>
                  <div className={`font-medium ${(selectedTrader.pnl || 0) >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                    ${selectedTrader.pnl?.toFixed(2)}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">عدد الصفقات</div>
                  <div className="font-medium">{selectedTrader.trade_count || 0}</div>
                </div>
              </div>
              <div>
                <div className="text-sm text-muted-foreground">تاريخ الإنشاء</div>
                <div className="font-medium">{new Date(selectedTrader.created_at).toLocaleString('ar-SA')}</div>
              </div>
              <div>
                <div className="text-sm text-muted-foreground">آخر تحديث</div>
                <div className="font-medium">{new Date(selectedTrader.updated_at).toLocaleString('ar-SA')}</div>
              </div>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
