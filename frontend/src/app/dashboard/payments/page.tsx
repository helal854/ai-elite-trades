'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { Payment } from '@/types/api';
import { Search, RefreshCw, DollarSign, CheckCircle, XCircle, Clock, RotateCcw } from 'lucide-react';

export default function PaymentsPage() {
  const [payments, setPayments] = useState<Payment[]>([]);
  const [filteredPayments, setFilteredPayments] = useState<Payment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [currencyFilter, setCurrencyFilter] = useState<string>('all');
  const [selectedPayment, setSelectedPayment] = useState<Payment | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchPayments = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getPayments();
      setPayments(data);
      setFilteredPayments(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل المدفوعات');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPayments();
  }, []);

  useEffect(() => {
    let filtered = payments;
    
    if (searchTerm) {
      filtered = filtered.filter(payment =>
        payment.payment_id?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        payment.order_id?.toString().includes(searchTerm) ||
        payment.user_id?.toString().includes(searchTerm)
      );
    }

    if (statusFilter !== 'all') {
      filtered = filtered.filter(payment => payment.status === statusFilter);
    }

    if (currencyFilter !== 'all') {
      filtered = filtered.filter(payment => payment.currency === currencyFilter);
    }

    setFilteredPayments(filtered);
  }, [searchTerm, statusFilter, currencyFilter, payments]);

  // Get unique currencies
  const uniqueCurrencies = Array.from(new Set(payments.map(p => p.currency)));

  // Calculate totals
  const totalAmount = payments
    .filter(p => p.status === 'CONFIRMED')
    .reduce((sum, p) => sum + p.amount, 0);

  const columns: Column<Payment>[] = [
    { key: 'id', label: 'المعرف' },
    {
      key: 'payment_id',
      label: 'معرف الدفع',
      className: 'font-mono text-xs',
      render: (value) => (
        <span className="truncate max-w-[150px] block" title={value}>
          {value}
        </span>
      ),
    },
    { key: 'user_id', label: 'معرف المستخدم' },
    { key: 'order_id', label: 'معرف الطلب' },
    {
      key: 'amount',
      label: 'المبلغ',
      render: (value, payment) => (
        <span className="font-medium">
          {value.toFixed(2)} {payment.currency}
        </span>
      ),
    },
    {
      key: 'currency',
      label: 'العملة',
      render: (value) => (
        <span className="px-2 py-1 bg-muted rounded text-xs font-mono">
          {value}
        </span>
      ),
    },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          value === 'CONFIRMED' ? 'text-green-500' :
          value === 'PENDING' ? 'text-yellow-500' :
          value === 'FAILED' ? 'text-red-500' :
          'text-gray-500'
        }`}>
          {value === 'CONFIRMED' ? <CheckCircle className="w-4 h-4" /> :
           value === 'PENDING' ? <Clock className="w-4 h-4" /> :
           value === 'FAILED' ? <XCircle className="w-4 h-4" /> :
           <RotateCcw className="w-4 h-4" />}
          {value === 'CONFIRMED' ? 'مؤكد' :
           value === 'PENDING' ? 'معلق' :
           value === 'FAILED' ? 'فشل' : 'مسترد'}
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
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">المدفوعات</h1>
            <p className="text-muted-foreground">عرض وإدارة مدفوعات NOWPayments (BTC/USDT)</p>
          </div>
          <button
            onClick={fetchPayments}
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
                placeholder="بحث بمعرف الدفع أو الطلب أو المستخدم..."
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
            <option value="PENDING">معلق</option>
            <option value="CONFIRMED">مؤكد</option>
            <option value="FAILED">فشل</option>
            <option value="REFUNDED">مسترد</option>
          </select>

          <select
            value={currencyFilter}
            onChange={(e) => setCurrencyFilter(e.target.value)}
            className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="all">جميع العملات</option>
            {uniqueCurrencies.map(currency => (
              <option key={currency} value={currency}>{currency}</option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي المدفوعات</div>
            <div className="text-2xl font-bold">{payments.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">معلق</div>
            <div className="text-2xl font-bold text-yellow-500">
              {payments.filter(p => p.status === 'PENDING').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مؤكد</div>
            <div className="text-2xl font-bold text-green-500">
              {payments.filter(p => p.status === 'CONFIRMED').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">فشل</div>
            <div className="text-2xl font-bold text-red-500">
              {payments.filter(p => p.status === 'FAILED').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي المبلغ</div>
            <div className="text-2xl font-bold text-blue-500">
              ${totalAmount.toFixed(2)}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredPayments}
          onView={(payment) => {
            setSelectedPayment(payment);
            setShowModal(true);
          }}
          emptyMessage="لا توجد مدفوعات"
        />
      </div>

      <Modal isOpen={showModal} onClose={() => setShowModal(false)} title="تفاصيل المدفوعة" size="lg">
        {selectedPayment && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedPayment.id} />
                <ModalField
                  label="معرف الدفع"
                  value={<span className="font-mono text-xs">{selectedPayment.payment_id}</span>}
                />
                <ModalField label="معرف المستخدم" value={selectedPayment.user_id} />
                <ModalField label="معرف الطلب" value={selectedPayment.order_id} />
                <ModalField
                  label="المبلغ"
                  value={`${selectedPayment.amount.toFixed(2)} ${selectedPayment.currency}`}
                  className="font-bold text-lg"
                />
                <ModalField
                  label="العملة"
                  value={<span className="font-mono">{selectedPayment.currency}</span>}
                />
                <ModalField
                  label="الحالة"
                  value={
                    <span className={
                      selectedPayment.status === 'CONFIRMED' ? 'text-green-500' :
                      selectedPayment.status === 'PENDING' ? 'text-yellow-500' :
                      selectedPayment.status === 'FAILED' ? 'text-red-500' :
                      'text-gray-500'
                    }>
                      {selectedPayment.status === 'CONFIRMED' ? 'مؤكد' :
                       selectedPayment.status === 'PENDING' ? 'معلق' :
                       selectedPayment.status === 'FAILED' ? 'فشل' : 'مسترد'}
                    </span>
                  }
                />
                <ModalField
                  label="طريقة الدفع"
                  value={selectedPayment.payment_method || 'غير متوفر'}
                />
              </div>
            </ModalSection>

            <ModalSection title="التواريخ">
              <div className="grid grid-cols-2 gap-4">
                <ModalField
                  label="تاريخ الإنشاء"
                  value={new Date(selectedPayment.created_at).toLocaleString('ar-SA')}
                />
                <ModalField
                  label="آخر تحديث"
                  value={new Date(selectedPayment.updated_at).toLocaleString('ar-SA')}
                />
              </div>
            </ModalSection>

            <ModalSection title="ملاحظات">
              <div className="bg-blue-500/10 p-4 rounded-lg">
                <p className="text-sm">
                  <strong>NOWPayments:</strong> نظام الدفع بالعملات المشفرة (BTC/USDT) مع التحقق من Webhook للتأكيد التلقائي.
                </p>
              </div>
            </ModalSection>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
