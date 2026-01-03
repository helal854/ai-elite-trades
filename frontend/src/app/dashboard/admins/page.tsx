'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalFooter } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { Admin } from '@/types/api';
import { Search, RefreshCw, Plus, Shield, CheckCircle, XCircle } from 'lucide-react';

export default function AdminsPage() {
  const [admins, setAdmins] = useState<Admin[]>([]);
  const [filteredAdmins, setFilteredAdmins] = useState<Admin[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('all');
  const [selectedAdmin, setSelectedAdmin] = useState<Admin | null>(null);
  const [showViewModal, setShowViewModal] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);

  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    role: 'SUPPORT' as 'OWNER' | 'OPS' | 'FINANCE' | 'SUPPORT',
    is_active: true,
  });

  const fetchAdmins = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getAdmins();
      setAdmins(data);
      setFilteredAdmins(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل المسؤولين');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAdmins();
  }, []);

  useEffect(() => {
    let filtered = admins;
    if (searchTerm) {
      filtered = filtered.filter(admin =>
        admin.username?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        admin.email?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    if (roleFilter !== 'all') {
      filtered = filtered.filter(admin => admin.role === roleFilter);
    }
    setFilteredAdmins(filtered);
  }, [searchTerm, roleFilter, admins]);

  const handleDelete = async (admin: Admin) => {
    if (admin.role === 'OWNER') {
      alert('لا يمكن حذف المالك');
      return;
    }
    if (!confirm('هل أنت متأكد من حذف هذا المسؤول؟')) return;
    try {
      await apiClient.deleteAdmin(admin.id);
      await fetchAdmins();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل حذف المسؤول');
    }
  };

  const handleCreate = async () => {
    try {
      await apiClient.createAdmin(formData);
      setShowCreateModal(false);
      resetForm();
      await fetchAdmins();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل إنشاء المسؤول');
    }
  };

  const handleUpdate = async () => {
    if (!selectedAdmin) return;
    try {
      const updateData = { ...formData };
      if (!updateData.password) {
        delete updateData.password;
      }
      await apiClient.updateAdmin(selectedAdmin.id, updateData);
      setShowEditModal(false);
      resetForm();
      await fetchAdmins();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث المسؤول');
    }
  };

  const resetForm = () => {
    setFormData({
      username: '',
      email: '',
      password: '',
      role: 'SUPPORT',
      is_active: true,
    });
  };

  const openEditModal = (admin: Admin) => {
    setSelectedAdmin(admin);
    setFormData({
      username: admin.username,
      email: admin.email,
      password: '',
      role: admin.role,
      is_active: admin.is_active,
    });
    setShowEditModal(true);
  };

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case 'OWNER': return 'bg-purple-500/20 text-purple-500';
      case 'OPS': return 'bg-blue-500/20 text-blue-500';
      case 'FINANCE': return 'bg-green-500/20 text-green-500';
      case 'SUPPORT': return 'bg-yellow-500/20 text-yellow-500';
      default: return 'bg-gray-500/20 text-gray-500';
    }
  };

  const getRoleLabel = (role: string) => {
    switch (role) {
      case 'OWNER': return 'مالك';
      case 'OPS': return 'عمليات';
      case 'FINANCE': return 'مالية';
      case 'SUPPORT': return 'دعم';
      default: return role;
    }
  };

  const columns: Column<Admin>[] = [
    { key: 'id', label: 'المعرف' },
    { key: 'username', label: 'اسم المستخدم', className: 'font-medium' },
    { key: 'email', label: 'البريد الإلكتروني' },
    {
      key: 'role',
      label: 'الدور',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs flex items-center gap-1 w-fit ${getRoleBadgeColor(value)}`}>
          <Shield className="w-3 h-3" />
          {getRoleLabel(value)}
        </span>
      ),
    },
    {
      key: 'is_active',
      label: 'الحالة',
      render: (value) => (
        <span className={`flex items-center gap-1 ${value ? 'text-green-500' : 'text-red-500'}`}>
          {value ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
          {value ? 'نشط' : 'معطل'}
        </span>
      ),
    },
    {
      key: 'last_login',
      label: 'آخر تسجيل دخول',
      render: (value) => value ? new Date(value).toLocaleString('ar-SA', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }) : <span className="text-muted-foreground">لم يسجل دخول</span>,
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
            <h1 className="text-3xl font-bold">إدارة المسؤولين</h1>
            <p className="text-muted-foreground">إدارة حسابات المسؤولين والصلاحيات (RBAC)</p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setShowCreateModal(true)}
              className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              إضافة مسؤول
            </button>
            <button
              onClick={fetchAdmins}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              تحديث
            </button>
          </div>
        </div>

        {error && <div className="p-4 bg-destructive/10 text-destructive rounded-lg">{error}</div>}

        <div className="flex gap-4 flex-wrap">
          <div className="flex-1 min-w-[300px]">
            <div className="relative">
              <Search className="absolute right-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-5 h-5" />
              <input
                type="text"
                placeholder="بحث باسم المستخدم أو البريد الإلكتروني..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="all">جميع الأدوار</option>
            <option value="OWNER">مالك</option>
            <option value="OPS">عمليات</option>
            <option value="FINANCE">مالية</option>
            <option value="SUPPORT">دعم</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي</div>
            <div className="text-2xl font-bold">{admins.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مالك</div>
            <div className="text-2xl font-bold text-purple-500">
              {admins.filter(a => a.role === 'OWNER').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">عمليات</div>
            <div className="text-2xl font-bold text-blue-500">
              {admins.filter(a => a.role === 'OPS').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">مالية</div>
            <div className="text-2xl font-bold text-green-500">
              {admins.filter(a => a.role === 'FINANCE').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">دعم</div>
            <div className="text-2xl font-bold text-yellow-500">
              {admins.filter(a => a.role === 'SUPPORT').length}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredAdmins}
          onView={(admin) => {
            setSelectedAdmin(admin);
            setShowViewModal(true);
          }}
          onEdit={openEditModal}
          onDelete={handleDelete}
          emptyMessage="لا يوجد مسؤولون"
        />
      </div>

      {/* View Modal */}
      <Modal isOpen={showViewModal} onClose={() => setShowViewModal(false)} title="تفاصيل المسؤول" size="md">
        {selectedAdmin && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <ModalField label="المعرف" value={selectedAdmin.id} />
              <ModalField label="اسم المستخدم" value={selectedAdmin.username} />
              <ModalField label="البريد الإلكتروني" value={selectedAdmin.email} className="col-span-2" />
              <ModalField label="الدور" value={getRoleLabel(selectedAdmin.role)} />
              <ModalField label="الحالة" value={selectedAdmin.is_active ? 'نشط' : 'معطل'} />
              <ModalField
                label="آخر تسجيل دخول"
                value={selectedAdmin.last_login ? new Date(selectedAdmin.last_login).toLocaleString('ar-SA') : 'لم يسجل دخول'}
                className="col-span-2"
              />
              <ModalField
                label="تاريخ الإنشاء"
                value={new Date(selectedAdmin.created_at).toLocaleString('ar-SA')}
                className="col-span-2"
              />
            </div>
          </div>
        )}
      </Modal>

      {/* Create/Edit Modal */}
      <Modal
        isOpen={showCreateModal || showEditModal}
        onClose={() => {
          setShowCreateModal(false);
          setShowEditModal(false);
          resetForm();
        }}
        title={showCreateModal ? 'إضافة مسؤول جديد' : 'تعديل المسؤول'}
        size="md"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-2">اسم المستخدم</label>
            <input
              type="text"
              value={formData.username}
              onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="username"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">البريد الإلكتروني</label>
            <input
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="admin@example.com"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              {showCreateModal ? 'كلمة المرور' : 'كلمة المرور (اتركها فارغة للاحتفاظ بالحالية)'}
            </label>
            <input
              type="password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="••••••••"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">الدور</label>
            <select
              value={formData.role}
              onChange={(e) => setFormData({ ...formData, role: e.target.value as any })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="SUPPORT">دعم (SUPPORT)</option>
              <option value="FINANCE">مالية (FINANCE)</option>
              <option value="OPS">عمليات (OPS)</option>
              <option value="OWNER">مالك (OWNER)</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="admin_active"
              checked={formData.is_active}
              onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
              className="w-4 h-4"
            />
            <label htmlFor="admin_active" className="text-sm">تفعيل الحساب</label>
          </div>

          <ModalFooter>
            <button
              onClick={() => {
                setShowCreateModal(false);
                setShowEditModal(false);
                resetForm();
              }}
              className="px-4 py-2 bg-muted text-foreground rounded-lg hover:bg-muted/80 transition-colors"
            >
              إلغاء
            </button>
            <button
              onClick={showCreateModal ? handleCreate : handleUpdate}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors"
            >
              {showCreateModal ? 'إنشاء' : 'تحديث'}
            </button>
          </ModalFooter>
        </div>
      </Modal>
    </DashboardLayout>
  );
}
