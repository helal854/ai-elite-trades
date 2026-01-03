'use client';
import { useState, useEffect } from 'react';
import DashboardLayout from '@/components/dashboard/DashboardLayout';
import DataTable, { Column } from '@/components/DataTable';
import Modal, { ModalField, ModalSection } from '@/components/Modal';
import { apiClient } from '@/lib/api';
import { AIDecision } from '@/types/api';
import { Search, RefreshCw, CheckCircle, XCircle, Brain } from 'lucide-react';

export default function AIDecisionsPage() {
  const [decisions, setDecisions] = useState<AIDecision[]>([]);
  const [filteredDecisions, setFilteredDecisions] = useState<AIDecision[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [decisionFilter, setDecisionFilter] = useState<string>('all');
  const [selectedDecision, setSelectedDecision] = useState<AIDecision | null>(null);
  const [showModal, setShowModal] = useState(false);

  // Fetch AI decisions
  const fetchDecisions = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.getAIDecisions();
      setDecisions(data);
      setFilteredDecisions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'فشل تحميل قرارات الذكاء الاصطناعي');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDecisions();
  }, []);

  // Filter decisions
  useEffect(() => {
    let filtered = decisions;

    if (searchTerm) {
      filtered = filtered.filter(decision =>
        decision.signal_id?.toString().includes(searchTerm) ||
        decision.id?.toString().includes(searchTerm)
      );
    }

    if (decisionFilter !== 'all') {
      filtered = filtered.filter(decision => decision.gpt_decision === decisionFilter);
    }

    setFilteredDecisions(filtered);
  }, [searchTerm, decisionFilter, decisions]);

  // Define table columns
  const columns: Column<AIDecision>[] = [
    {
      key: 'id',
      label: 'المعرف',
    },
    {
      key: 'signal_id',
      label: 'معرف الإشارة',
      className: 'font-medium',
    },
    {
      key: 'ta_passed',
      label: 'التحليل الفني',
      render: (value) => (
        <span className={`flex items-center gap-1 ${value ? 'text-green-500' : 'text-red-500'}`}>
          {value ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
          {value ? 'نجح' : 'فشل'}
        </span>
      ),
    },
    {
      key: 'gpt_decision',
      label: 'قرار GPT-4o',
      render: (value) => (
        <span className={`flex items-center gap-1 ${
          value === 'APPROVE' ? 'text-green-500' : 'text-red-500'
        }`}>
          <Brain className="w-4 h-4" />
          {value === 'APPROVE' ? 'موافقة' : 'رفض'}
        </span>
      ),
    },
    {
      key: 'confidence_score',
      label: 'درجة الثقة',
      render: (value) => {
        const percentage = (value * 100).toFixed(1);
        const color = value >= 0.85 ? 'text-green-500' : value >= 0.7 ? 'text-yellow-500' : 'text-red-500';
        return <span className={`font-medium ${color}`}>{percentage}%</span>;
      },
    },
    {
      key: 'gpt_reasoning',
      label: 'السبب',
      render: (value) => (
        <span className="text-sm truncate max-w-xs block" title={value}>
          {value || 'غير متوفر'}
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
            <h1 className="text-3xl font-bold">قرارات الذكاء الاصطناعي</h1>
            <p className="text-muted-foreground">عرض قرارات GPT-4o والتحليل الفني للإشارات</p>
          </div>
          <button
            onClick={fetchDecisions}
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
                placeholder="بحث بمعرف الإشارة أو المعرف..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pr-10 pl-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>

          <select
            value={decisionFilter}
            onChange={(e) => setDecisionFilter(e.target.value)}
            className="px-4 py-2 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="all">جميع القرارات</option>
            <option value="APPROVE">موافقة</option>
            <option value="REJECT">رفض</option>
          </select>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">إجمالي القرارات</div>
            <div className="text-2xl font-bold">{decisions.length}</div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">موافقة</div>
            <div className="text-2xl font-bold text-green-500">
              {decisions.filter(d => d.gpt_decision === 'APPROVE').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">رفض</div>
            <div className="text-2xl font-bold text-red-500">
              {decisions.filter(d => d.gpt_decision === 'REJECT').length}
            </div>
          </div>
          <div className="p-4 bg-card border border-border rounded-lg">
            <div className="text-sm text-muted-foreground">نجح TA</div>
            <div className="text-2xl font-bold text-blue-500">
              {decisions.filter(d => d.ta_passed).length}
            </div>
          </div>
        </div>

        {/* Decisions Table */}
        <DataTable
          columns={columns}
          data={filteredDecisions}
          onView={(decision) => {
            setSelectedDecision(decision);
            setShowModal(true);
          }}
          emptyMessage="لا توجد قرارات"
        />
      </div>

      {/* Decision Details Modal */}
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title="تفاصيل قرار الذكاء الاصطناعي"
        size="lg"
      >
        {selectedDecision && (
          <div className="space-y-6">
            <ModalSection title="معلومات أساسية">
              <div className="grid grid-cols-2 gap-4">
                <ModalField label="المعرف" value={selectedDecision.id} />
                <ModalField label="معرف الإشارة" value={selectedDecision.signal_id} />
                <ModalField
                  label="التحليل الفني"
                  value={
                    <span className={selectedDecision.ta_passed ? 'text-green-500' : 'text-red-500'}>
                      {selectedDecision.ta_passed ? '✓ نجح' : '✗ فشل'}
                    </span>
                  }
                />
                <ModalField
                  label="قرار GPT-4o"
                  value={
                    <span className={selectedDecision.gpt_decision === 'APPROVE' ? 'text-green-500' : 'text-red-500'}>
                      {selectedDecision.gpt_decision === 'APPROVE' ? 'موافقة' : 'رفض'}
                    </span>
                  }
                />
                <ModalField
                  label="درجة الثقة"
                  value={`${(selectedDecision.confidence_score * 100).toFixed(1)}%`}
                  className="col-span-2"
                />
              </div>
            </ModalSection>

            {selectedDecision.ta_result && (
              <ModalSection title="نتائج التحليل الفني">
                <div className="bg-muted/30 p-4 rounded-lg">
                  <pre className="text-sm whitespace-pre-wrap" dir="ltr">
                    {JSON.stringify(selectedDecision.ta_result, null, 2)}
                  </pre>
                </div>
              </ModalSection>
            )}

            {selectedDecision.gpt_reasoning && (
              <ModalSection title="تفسير GPT-4o">
                <div className="bg-muted/30 p-4 rounded-lg">
                  <p className="text-sm whitespace-pre-wrap">{selectedDecision.gpt_reasoning}</p>
                </div>
              </ModalSection>
            )}

            <ModalSection title="التاريخ">
              <ModalField
                label="تاريخ الإنشاء"
                value={new Date(selectedDecision.created_at).toLocaleString('ar-SA')}
              />
            </ModalSection>
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
