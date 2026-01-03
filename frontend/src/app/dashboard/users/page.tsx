'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { User } from '@/types/api';
import { Search, RefreshCw, Users as UsersIcon } from 'lucide-react';

export default function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [filteredUsers, setFilteredUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchUsers = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getUsers();
      setUsers(data);
      setFilteredUsers(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل المستخدمين');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  useEffect(() => {
    let filtered = users;
    if (searchTerm) {
      filtered = filtered.filter(user =>
        user.username?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        user.telegram_user_id?.includes(searchTerm) ||
        user.first_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        user.last_name?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    if (statusFilter !== 'all') {
      filtered = filtered.filter(user => user.status === statusFilter);
    }
    setFilteredUsers(filtered);
  }, [searchTerm, statusFilter, users]);

  const columns: Column<User>[] = [
    { key: 'id', label: 'المعرف' },
    {
      key: 'telegram_user_id',
      label: 'Telegram ID',
      className: 'font-mono text-xs',
    },
    {
      key: 'username',
      label: 'اسم المستخدم',
      render: (value) => value ? <span className="font-medium">@{value}</span> : <span className="text-muted-foreground">غير متوفر</span>,
    },
    {
      key: 'first_name',
      label: 'الاسم',
      render: (value, user) => {
        const fullName = [user.first_name, user.last_name].filter(Boolean).join(' ');
        return fullName || <span className="text-muted-foreground">غير متوفر</span>;
      },
    },
    {
      key: 'status',
      label: 'الحالة',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs ${
          value === 'ACTIVE' ? 'bg-green-500/20 text-green-500' :
          value === 'SUSPENDED' ? 'bg-yellow-500/20 text-yellow-500' :
          'bg-red-500/20 text-red-500'
        }`}>
          {value === 'ACTIVE' ? 'نشط' :
           value === 'SUSPENDED' ? 'معلق' : 'محظور'}
        </span>
      ),
    },
    {
      key: 'created_at',
      label: 'تاريخ التسجيل',
      render: (value) => new Date(value).toLocaleString('ar-SA', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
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
            <h1 className="text-3xl font-bold">المستخدمون</h1>
            <p className="text-muted-foreground">عرض وإدارة المشتركين في النظام</p>
          </div>
          <button
            onClick={fetchUsers}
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
                placeholder="بحث بالاسم أو اسم المستخدم أو Telegram ID..."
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
            <option value="SUSPENDED">معلق</option>
            <option value="BANNED">محظور</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي المستخدمين</div>
            <div className="text-2xl font-bold">{users.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">نشط</div>
            <div className="text-2xl font-bold text-green-500">
              {users.filter(u => u.status === 'ACTIVE').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">معلق</div>
            <div className="text-2xl font-bold text-yellow-500">
              {users.filter(u => u.status === 'SUSPENDED').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">محظور</div>
            <div className="text-2xl font-bold text-red-500">
              {users.filter(u => u.status === 'BANNED').length}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredUsers}
          onView={(user) => {
            setSelectedUser(user);
            setShowModal(true);
          }}
          emptyMessage="لا يوجد مستخدمون"
        />
      </div>

      <Modal isOpen={showModal} onClose={() => setShowModal(false)} title="تفاصيل المستخدم" size="md">
        {selectedUser && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedUser.id} />
                <ModalField
                  label="Telegram ID"
                  value={<span className="font-mono">{selectedUser.telegram_user_id}</span>}
                />
                <ModalField
                  label="اسم المستخدم"
                  value={selectedUser.username ? `@${selectedUser.username}` : 'غير متوفر'}
                />
                <ModalField
                  label="الاسم الأول"
                  value={selectedUser.first_name || 'غير متوفر'}
                />
                <ModalField
                  label="الاسم الأخير"
                  value={selectedUser.last_name || 'غير متوفر'}
                />
                <ModalField
                  label="الحالة"
                  value={
                    <span className={
                      selectedUser.status === 'ACTIVE' ? 'text-green-500' :
                      selectedUser.status === 'SUSPENDED' ? 'text-yellow-500' :
                      'text-red-500'
                    }>
                      {selectedUser.status === 'ACTIVE' ? 'نشط' :
                       selectedUser.status === 'SUSPENDED' ? 'معلق' : 'محظور'}
                    </span>
                  }
                />
              </div>
            </ModalSection>

            <ModalSection title="التواريخ">
              <ModalField
                label="تاريخ التسجيل"
                value={new Date(selectedUser.created_at).toLocaleString('ar-SA')}
              />
            </ModalSection>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
