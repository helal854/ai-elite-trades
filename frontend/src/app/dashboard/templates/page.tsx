'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalFooter } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { MessageTemplate } from '@/types/api';
import { Search, RefreshCw, Plus, FileText, CheckCircle, XCircle } from 'lucide-react';

export default function TemplatesPage() {
  const [templates, setTemplates] = useState<MessageTemplate[]>([]);
  const [filteredTemplates, setFilteredTemplates] = useState<MessageTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [selectedTemplate, setSelectedTemplate] = useState<MessageTemplate | null>(null);
  const [showViewModal, setShowViewModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  
  // Form state
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    template_type: 'CUSTOM',
    content: '',
    is_active: true,
  });

  const fetchTemplates = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getTemplates();
      setTemplates(data);
      setFilteredTemplates(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل القوالب');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTemplates();
  }, []);

  useEffect(() => {
    let filtered = templates;
    if (searchTerm) {
      filtered = filtered.filter(template =>
        template.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        template.description?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    if (typeFilter !== 'all') {
      filtered = filtered.filter(template => template.template_type === typeFilter);
    }
    setFilteredTemplates(filtered);
  }, [searchTerm, typeFilter, templates]);

  const handleDelete = async (template: MessageTemplate) => {
    if (!confirm('هل أنت متأكد من حذف هذا القالب؟')) return;
    try {
      await apiClient.deleteTemplate(template.id);
      await fetchTemplates();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل حذف القالب');
    }
  };

  const handleCreate = async () => {
    try {
      await apiClient.createTemplate(formData);
      setShowCreateModal(false);
      resetForm();
      await fetchTemplates();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل إنشاء القالب');
    }
  };

  const handleUpdate = async () => {
    if (!selectedTemplate) return;
    try {
      await apiClient.updateTemplate(selectedTemplate.id, formData);
      setShowEditModal(false);
      resetForm();
      await fetchTemplates();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث القالب');
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      template_type: 'CUSTOM',
      content: '',
      is_active: true,
    });
  };

  const openEditModal = (template: MessageTemplate) => {
    setSelectedTemplate(template);
    setFormData({
      name: template.name,
      description: template.description || '',
      template_type: template.template_type,
      content: template.content,
      is_active: template.is_active,
    });
    setShowEditModal(true);
  };

  const columns: Column<MessageTemplate>[] = [
    { key: 'id', label: 'المعرف' },
    { key: 'name', label: 'الاسم', className: 'font-medium' },
    {
      key: 'template_type',
      label: 'النوع',
      render: (value) => (
        <span className="text-sm px-2 py-1 bg-muted rounded">
          {value === 'SIGNAL_OPEN' ? 'فتح إشارة' :
           value === 'SIGNAL_SCALE_IN' ? 'زيادة إشارة' :
           value === 'SIGNAL_CLOSE' ? 'إغلاق إشارة' :
           value === 'SUBSCRIPTION_WELCOME' ? 'ترحيب' : 'مخصص'}
        </span>
      ),
    },
    {
      key: 'description',
      label: 'الوصف',
      render: (value) => (
        <span className="text-sm truncate max-w-xs block" title={value}>
          {value || 'غير متوفر'}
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
      key: 'created_at',
      label: 'التاريخ',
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
            <h1 className="text-3xl font-bold">قوالب الرسائل</h1>
            <p className="text-muted-foreground">إدارة قوالب رسائل Telegram</p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setShowCreateModal(true)}
              className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              إنشاء قالب
            </button>
            <button
              onClick={fetchTemplates}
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
                placeholder="بحث بالاسم أو الوصف..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="all">جميع الأنواع</option>
            <option value="SIGNAL_OPEN">فتح إشارة</option>
            <option value="SIGNAL_SCALE_IN">زيادة إشارة</option>
            <option value="SIGNAL_CLOSE">إغلاق إشارة</option>
            <option value="SUBSCRIPTION_WELCOME">ترحيب</option>
            <option value="CUSTOM">مخصص</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي القوالب</div>
            <div className="text-2xl font-bold">{templates.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">نشط</div>
            <div className="text-2xl font-bold text-green-500">
              {templates.filter(t => t.is_active).length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">معطل</div>
            <div className="text-2xl font-bold text-red-500">
              {templates.filter(t => !t.is_active).length}
            </div>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredTemplates}
          onView={(template) => {
            setSelectedTemplate(template);
            setShowViewModal(true);
          }}
          onEdit={openEditModal}
          onDelete={handleDelete}
          emptyMessage="لا توجد قوالب"
        />
      </div>

      {/* View Modal */}
      <Modal isOpen={showViewModal} onClose={() => setShowViewModal(false)} title="تفاصيل القالب" size="lg">
        {selectedTemplate && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <ModalField label="المعرف" value={selectedTemplate.id} />
              <ModalField label="الاسم" value={selectedTemplate.name} />
              <ModalField label="النوع" value={selectedTemplate.template_type} />
              <ModalField
                label="الحالة"
                value={selectedTemplate.is_active ? 'نشط' : 'معطل'}
              />
            </div>
            {selectedTemplate.description && (
              <ModalField label="الوصف" value={selectedTemplate.description} className="col-span-2" />
            )}
            <div>
              <div className="text-sm text-muted-foreground mb-2">محتوى القالب</div>
              <div className="bg-muted/30 p-4 rounded-lg">
                <pre className="text-sm whitespace-pre-wrap">{selectedTemplate.content}</pre>
              </div>
            </div>
            {selectedTemplate.variables && selectedTemplate.variables.length > 0 && (
              <div>
                <div className="text-sm text-muted-foreground mb-2">المتغيرات المتاحة</div>
                <div className="flex flex-wrap gap-2">
                  {selectedTemplate.variables.map((variable, index) => (
                    <span key={index} className="px-2 py-1 bg-primary/20 text-primary rounded text-sm">
                      {`{${variable}}`}
                    </span>
                  ))}
                </div>
              </div>
            )}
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
        title={showCreateModal ? 'إنشاء قالب جديد' : 'تعديل القالب'}
        size="lg"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-2">الاسم</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="اسم القالب"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">النوع</label>
            <select
              value={formData.template_type}
              onChange={(e) => setFormData({ ...formData, template_type: e.target.value })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="SIGNAL_OPEN">فتح إشارة</option>
              <option value="SIGNAL_SCALE_IN">زيادة إشارة</option>
              <option value="SIGNAL_CLOSE">إغلاق إشارة</option>
              <option value="SUBSCRIPTION_WELCOME">ترحيب</option>
              <option value="CUSTOM">مخصص</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">الوصف</label>
            <input
              type="text"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="وصف القالب"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">المحتوى</label>
            <textarea
              value={formData.content}
              onChange={(e) => setFormData({ ...formData, content: e.target.value })}
              rows={10}
              className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary font-mono text-sm"
              placeholder="محتوى القالب مع المتغيرات مثل {symbol}, {price}, {side}..."
            />
            <p className="text-xs text-muted-foreground mt-1">
              استخدم المتغيرات بين أقواس معقوفة مثل: {'{symbol}'}, {'{price}'}, {'{side}'}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="is_active"
              checked={formData.is_active}
              onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
              className="w-4 h-4"
            />
            <label htmlFor="is_active" className="text-sm">تفعيل القالب</label>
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
