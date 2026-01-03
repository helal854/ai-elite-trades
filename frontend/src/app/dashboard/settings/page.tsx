'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalFooter } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { SystemSetting, ExternalAPI, Plugin } from '@/types/api';
import { RefreshCw, Settings as SettingsIcon, Plug, Globe, Save } from 'lucide-react';

type TabType = 'system' | 'plugins' | 'apis';

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<TabType>('system');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // System Settings
  const [settings, setSettings] = useState<SystemSetting[]>([]);
  const [selectedSetting, setSelectedSetting] = useState<SystemSetting | null>(null);
  const [showSettingModal, setShowSettingModal] = useState(false);
  const [settingValue, setSettingValue] = useState('');

  // Plugins
  const [plugins, setPlugins] = useState<Plugin[]>([]);
  const [selectedPlugin, setSelectedPlugin] = useState<Plugin | null>(null);
  const [showPluginModal, setShowPluginModal] = useState(false);
  const [pluginConfig, setPluginConfig] = useState('');

  // External APIs
  const [apis, setApis] = useState<ExternalAPI[]>([]);
  const [selectedAPI, setSelectedAPI] = useState<ExternalAPI | null>(null);
  const [showAPIModal, setShowAPIModal] = useState(false);
  const [apiData, setApiData] = useState({ base_url: '', is_active: true });

  const fetchData = async () => {
    setLoading(true);
    setError('');
    try {
      if (activeTab === 'system') {
        const data = await apiClient.getSettings();
        setSettings(data);
      } else if (activeTab === 'plugins') {
        const data = await apiClient.getPlugins();
        setPlugins(data);
      } else if (activeTab === 'apis') {
        const data = await apiClient.getExternalAPIs();
        setApis(data);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل البيانات');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [activeTab]);

  // System Settings Handlers
  const handleUpdateSetting = async () => {
    if (!selectedSetting) return;
    try {
      await apiClient.updateSetting(selectedSetting.key, settingValue);
      setShowSettingModal(false);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث الإعداد');
    }
  };

  // Plugin Handlers
  const handleUpdatePlugin = async () => {
    if (!selectedPlugin) return;
    try {
      const config = pluginConfig ? JSON.parse(pluginConfig) : null;
      await apiClient.updatePlugin(selectedPlugin.id, { config });
      setShowPluginModal(false);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث الإضافة');
    }
  };

  const togglePlugin = async (plugin: Plugin) => {
    try {
      await apiClient.updatePlugin(plugin.id, { is_active: !plugin.is_active });
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث حالة الإضافة');
    }
  };

  // API Handlers
  const handleUpdateAPI = async () => {
    if (!selectedAPI) return;
    try {
      await apiClient.updateExternalAPI(selectedAPI.id, apiData);
      setShowAPIModal(false);
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث API');
    }
  };

  const toggleAPI = async (api: ExternalAPI) => {
    try {
      await apiClient.updateExternalAPI(api.id, { is_active: !api.is_active });
      await fetchData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'فشل تحديث حالة API');
    }
  };

  // Table Columns
  const settingsColumns: Column<SystemSetting>[] = [
    { key: 'key', label: 'المفتاح', className: 'font-medium font-mono text-sm' },
    { key: 'value', label: 'القيمة', className: 'font-mono text-sm' },
    {
      key: 'description',
      label: 'الوصف',
      render: (value) => value || <span className="text-muted-foreground">غير متوفر</span>,
    },
    {
      key: 'updated_at',
      label: 'آخر تحديث',
      render: (value) => new Date(value).toLocaleString('ar-SA', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      }),
    },
  ];

  const pluginsColumns: Column<Plugin>[] = [
    { key: 'id', label: 'المعرف' },
    { key: 'name', label: 'الاسم', className: 'font-medium' },
    { key: 'plugin_type', label: 'النوع' },
    {
      key: 'is_active',
      label: 'الحالة',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs ${
          value ? 'bg-green-500/20 text-green-500' : 'bg-red-500/20 text-red-500'
        }`}>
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

  const apisColumns: Column<ExternalAPI>[] = [
    { key: 'id', label: 'المعرف' },
    { key: 'name', label: 'الاسم', className: 'font-medium' },
    { key: 'api_type', label: 'النوع' },
    {
      key: 'base_url',
      label: 'URL',
      render: (value) => <span className="font-mono text-xs truncate max-w-xs block">{value}</span>,
    },
    {
      key: 'is_active',
      label: 'الحالة',
      render: (value) => (
        <span className={`px-2 py-1 rounded-full text-xs ${
          value ? 'bg-green-500/20 text-green-500' : 'bg-red-500/20 text-red-500'
        }`}>
          {value ? 'نشط' : 'معطل'}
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
            <h1 className="text-3xl font-bold">الإعدادات</h1>
            <p className="text-muted-foreground">إدارة إعدادات النظام والإضافات والـ APIs</p>
          </div>
          <button
            onClick={fetchData}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            تحديث
          </button>
        </div>

        {error && <div className="p-4 bg-destructive/10 text-destructive rounded-lg">{error}</div>}

        {/* Tabs */}
        <div className="flex gap-2 border-b border-border">
          <button
            onClick={() => setActiveTab('system')}
            className={`px-4 py-2 flex items-center gap-2 transition-colors ${
              activeTab === 'system'
                ? 'border-b-2 border-primary text-primary'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            <SettingsIcon className="w-4 h-4" />
            إعدادات النظام
          </button>
          <button
            onClick={() => setActiveTab('plugins')}
            className={`px-4 py-2 flex items-center gap-2 transition-colors ${
              activeTab === 'plugins'
                ? 'border-b-2 border-primary text-primary'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            <Plug className="w-4 h-4" />
            الإضافات
          </button>
          <button
            onClick={() => setActiveTab('apis')}
            className={`px-4 py-2 flex items-center gap-2 transition-colors ${
              activeTab === 'apis'
                ? 'border-b-2 border-primary text-primary'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            <Globe className="w-4 h-4" />
            External APIs
          </button>
        </div>

        {/* Content */}
        {activeTab === 'system' && (
          <DataTable
            columns={settingsColumns}
            data={settings}
            onEdit={(setting) => {
              setSelectedSetting(setting);
              setSettingValue(setting.value);
              setShowSettingModal(true);
            }}
            emptyMessage="لا توجد إعدادات"
          />
        )}

        {activeTab === 'plugins' && (
          <DataTable
            columns={pluginsColumns}
            data={plugins}
            onView={(plugin) => {
              setSelectedPlugin(plugin);
              setPluginConfig(JSON.stringify(plugin.config || {}, null, 2));
              setShowPluginModal(true);
            }}
            onEdit={(plugin) => togglePlugin(plugin)}
            emptyMessage="لا توجد إضافات"
          />
        )}

        {activeTab === 'apis' && (
          <DataTable
            columns={apisColumns}
            data={apis}
            onView={(api) => {
              setSelectedAPI(api);
              setApiData({ base_url: api.base_url, is_active: api.is_active });
              setShowAPIModal(true);
            }}
            onEdit={(api) => toggleAPI(api)}
            emptyMessage="لا توجد APIs"
          />
        )}
      </div>

      {/* Setting Edit Modal */}
      <Modal
        isOpen={showSettingModal}
        onClose={() => setShowSettingModal(false)}
        title="تعديل الإعداد"
        size="md"
      >
        {selectedSetting && (
          <div className="space-y-4">
            <ModalField label="المفتاح" value={<span className="font-mono">{selectedSetting.key}</span>} />
            {selectedSetting.description && (
              <ModalField label="الوصف" value={selectedSetting.description} />
            )}
            <div>
              <label className="block text-sm font-medium mb-2">القيمة</label>
              <input
                type="text"
                value={settingValue}
                onChange={(e) => setSettingValue(e.target.value)}
                className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary font-mono"
              />
            </div>
            <ModalFooter>
              <button
                onClick={() => setShowSettingModal(false)}
                className="px-4 py-2 bg-muted text-foreground rounded-lg hover:bg-muted/80 transition-colors"
              >
                إلغاء
              </button>
              <button
                onClick={handleUpdateSetting}
                className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
              >
                <Save className="w-4 h-4" />
                حفظ
              </button>
            </ModalFooter>
          </div>
        )}
      </Modal>

      {/* Plugin Config Modal */}
      <Modal
        isOpen={showPluginModal}
        onClose={() => setShowPluginModal(false)}
        title="تكوين الإضافة"
        size="lg"
      >
        {selectedPlugin && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <ModalField label="الاسم" value={selectedPlugin.name} />
              <ModalField label="النوع" value={selectedPlugin.plugin_type} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">التكوين (JSON)</label>
              <textarea
                value={pluginConfig}
                onChange={(e) => setPluginConfig(e.target.value)}
                rows={10}
                className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary font-mono text-sm"
                dir="ltr"
              />
            </div>
            <ModalFooter>
              <button
                onClick={() => setShowPluginModal(false)}
                className="px-4 py-2 bg-muted text-foreground rounded-lg hover:bg-muted/80 transition-colors"
              >
                إلغاء
              </button>
              <button
                onClick={handleUpdatePlugin}
                className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
              >
                <Save className="w-4 h-4" />
                حفظ
              </button>
            </ModalFooter>
          </div>
        )}
      </Modal>

      {/* API Edit Modal */}
      <Modal
        isOpen={showAPIModal}
        onClose={() => setShowAPIModal(false)}
        title="تعديل API"
        size="md"
      >
        {selectedAPI && (
          <div className="space-y-4">
            <ModalField label="الاسم" value={selectedAPI.name} />
            <ModalField label="النوع" value={selectedAPI.api_type} />
            <div>
              <label className="block text-sm font-medium mb-2">Base URL</label>
              <input
                type="text"
                value={apiData.base_url}
                onChange={(e) => setApiData({ ...apiData, base_url: e.target.value })}
                className="w-full px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary font-mono text-sm"
                dir="ltr"
              />
            </div>
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="api_active"
                checked={apiData.is_active}
                onChange={(e) => setApiData({ ...apiData, is_active: e.target.checked })}
                className="w-4 h-4"
              />
              <label htmlFor="api_active" className="text-sm">تفعيل API</label>
            </div>
            <ModalFooter>
              <button
                onClick={() => setShowAPIModal(false)}
                className="px-4 py-2 bg-muted text-foreground rounded-lg hover:bg-muted/80 transition-colors"
              >
                إلغاء
              </button>
              <button
                onClick={handleUpdateAPI}
                className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-2"
              >
                <Save className="w-4 h-4" />
                حفظ
              </button>
            </ModalFooter>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
