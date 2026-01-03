'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { Subscription } from '@/types/api';
import { Search, RefreshCw, CreditCard, CheckCircle, XCircle, Clock } from 'lucide-react';

export default function SubscriptionsPage() {
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [filteredSubscriptions, setFilteredSubscriptions] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedSubscription, setSelectedSubscription] = useState<Subscription | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchSubscriptions = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getSubscriptions();
      setSubscriptions(data);
      setFilteredSubscriptions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل الاشتراكات');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubscriptions();
  }, []);

  useEffect(() => {
    let filtered = subscriptions;
    if (searchTerm) {
      filtered = filtered.filter(subscription =>
        subscription.user_id?.toString().includes(searchTerm) ||
        subscription.id?.toString().includes(searchTerm)
      );
    }
    if (statusFilter !== 'all') {
      filtered = filtered.filter(subscription => subscription.status === statusFilter);
    }
    setFilteredSubscriptions(filtered);
  }, [searchTerm, statusFilter, subscriptions]);

  const columns: Column<Subscription>[] = [
    { key: 'id', label: 'المعرف' },
    { key: 'user_id', label: 'معرف المستخدم' },
    { key: 'plan_id', label: 'معرف الخطة' },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          value === 'ACTIVE' ? 'text-green-500' :
          value === 'EXPIRED' ? 'text-red-500' :
          'text-gray-500'
        }`}>
          {value === 'ACTIVE' ? <CheckCircle className="w-4 h-4" /> :
           value === 'EXPIRED' ? <XCircle className="w-4 h-4" /> :
           <Clock className="w-4 h-4" />}
          {value === 'ACTIVE' ? 'نشط' :
           value === 'EXPIRED' ? 'منتهي' : 'ملغي'}
        </span>
      ),
    },
    {
      key: 'start_date',
      label: 'تاريخ البداية',
      render: (value) => new Date(value).toLocaleString('ar-SA', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      }),
    },
    {
      key: 'end_date',
      label: 'تاريخ الانتهاء',
      render: (value) => new Date(value).toLocaleString('ar-SA', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      }),
    },
    {
      key: 'auto_renew',
      label: 'تجديد تلقائي',
      render: (value) => (
        <span className={value ? 'text-green-500' : 'text-muted-foreground'}>
          {value ? '✓ نعم' : '✗ لا'}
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
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">الاشتراكات</h1>
            <p className="text-muted-foreground">عرض وإدارة اشتراكات المستخدمين</p>
          </div>
          <button
            onClick={fetchSubscriptions}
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
                placeholder="بحث بمعرف المستخدم أو معرف الاشتراك..."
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
            <option value="ACTIVE">نشط</option>
            <option value="EXPIRED">منتهي</option>
            <option value="CANCELLED">ملغي</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي الاشتراكات</div>
            <div className="text-2xl font-bold">{subscriptions.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">نشط</div>
            <div className="text-2xl font-bold text-green-500">
              {subscriptions.filter(s => s.status === 'ACTIVE').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">منتهي</div>
            <div className="text-2xl font-bold text-red-500">
              {subscriptions.filter(s => s.status === 'EXPIRED').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">تجديد تلقائي</div>
            <div className="text-2xl font-bold text-blue-500">
              {subscriptions.filter(s => s.auto_renew).length}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredSubscriptions}
          onView={(subscription) => {
            setSelectedSubscription(subscription);
            setShowModal(true);
          }}
          emptyMessage="لا توجد اشتراكات"
        />
      </div>

      <Modal isOpen={showModal} onClose={() => setShowModal(false)} title="تفاصيل الاشتراك" size="md">
        {selectedSubscription && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedSubscription.id} />
                <ModalField label="معرف المستخدم" value={selectedSubscription.user_id} />
                <ModalField label="معرف الخطة" value={selectedSubscription.plan_id} />
                <ModalField
                  label="الحالة"
                  value={
                    <span className={
                      selectedSubscription.status === 'ACTIVE' ? 'text-green-500' :
                      selectedSubscription.status === 'EXPIRED' ? 'text-red-500' :
                      'text-gray-500'
                    }>
                      {selectedSubscription.status === 'ACTIVE' ? 'نشط' :
                       selectedSubscription.status === 'EXPIRED' ? 'منتهي' : 'ملغي'}
                    </span>
                  }
                />
              </div>
            </ModalSection>

            <ModalSection title="التواريخ">
              <div className="grid grid-cols-2 gap-4">
                <ModalField
                  label="تاريخ البداية"
                  value={new Date(selectedSubscription.start_date).toLocaleString('ar-SA')}
                />
                <ModalField
                  label="تاريخ الانتهاء"
                  value={new Date(selectedSubscription.end_date).toLocaleString('ar-SA')}
                />
                <ModalField
                  label="تاريخ الإنشاء"
                  value={new Date(selectedSubscription.created_at).toLocaleString('ar-SA')}
                  className="col-span-2"
                />
              </div>
            </ModalSection>

            <ModalSection title="إعدادات">
              <ModalField
                label="التجديد التلقائي"
                value={selectedSubscription.auto_renew ? 'مفعّل' : 'معطّل'}
              />
            </ModalSection>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
