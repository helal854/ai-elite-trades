'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { apiClient } from '@/lib/api';
import { Activity, Database, Settings, LogOut, Menu, X, TrendingUp, Zap, Brain, Send, FileText, MessageSquare, Shield, Users, CreditCard, DollarSign, FileSearch } from 'lucide-react';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [admin, setAdmin] = useState<any>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => {
    const admin = apiClient.getAdmin();
    if (!admin) {
      router.push('/login');
    } else {
      setAdmin(admin);
    }
  }, [router]);

  const handleLogout = async () => {
    await apiClient.logout();
    router.push('/login');
  };

  if (!admin) return null;

  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar */}
      <aside className={`${sidebarOpen ? 'w-64' : 'w-0'} transition-all duration-300 bg-card border-l border-border overflow-hidden`}>
        <div className="p-6">
          <h1 className="text-2xl font-bold text-primary">AI Elite Trades</h1>
          <p className="text-sm text-muted-foreground">لوحة التحكم</p>
        </div>
        <nav className="px-4 space-y-1 overflow-y-auto" style={{ maxHeight: 'calc(100vh - 200px)' }}>
          <a href="/dashboard" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Activity className="w-4 h-4" />
            <span>لوحة المراقبة</span>
          </a>
          
          <div className="pt-4 pb-2 px-4 text-xs font-semibold text-muted-foreground">إدارة التداول</div>
          <a href="/dashboard/traders" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <TrendingUp className="w-4 h-4" />
            <span>المتداولون</span>
          </a>
          <a href="/dashboard/signals" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Zap className="w-4 h-4" />
            <span>الإشارات</span>
          </a>
          <a href="/dashboard/ai-decisions" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Brain className="w-4 h-4" />
            <span>قرارات AI</span>
          </a>
          
          <div className="pt-4 pb-2 px-4 text-xs font-semibold text-muted-foreground">الرسائل</div>
          <a href="/dashboard/outbox" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Send className="w-4 h-4" />
            <span>Outbox</span>
          </a>
          <a href="/dashboard/templates" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <FileText className="w-4 h-4" />
            <span>القوالب</span>
          </a>
          <a href="/dashboard/telegram-messages" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <MessageSquare className="w-4 h-4" />
            <span>رسائل Telegram</span>
          </a>
          
          <div className="pt-4 pb-2 px-4 text-xs font-semibold text-muted-foreground">المستخدمون والمدفوعات</div>
          <a href="/dashboard/users" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Users className="w-4 h-4" />
            <span>المستخدمون</span>
          </a>
          <a href="/dashboard/subscriptions" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <CreditCard className="w-4 h-4" />
            <span>الاشتراكات</span>
          </a>
          <a href="/dashboard/payments" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <DollarSign className="w-4 h-4" />
            <span>المدفوعات</span>
          </a>
          
          <div className="pt-4 pb-2 px-4 text-xs font-semibold text-muted-foreground">النظام</div>
          <a href="/dashboard/admins" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Shield className="w-4 h-4" />
            <span>المسؤولون</span>
          </a>
          <a href="/dashboard/audit-logs" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <FileSearch className="w-4 h-4" />
            <span>سجلات التدقيق</span>
          </a>
          <a href="/dashboard/settings" className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-accent transition-colors text-sm">
            <Settings className="w-4 h-4" />
            <span>الإعدادات</span>
          </a>
        </nav>
        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-border">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium">{admin.name}</p>
              <p className="text-xs text-muted-foreground">{admin.role}</p>
            </div>
            <button onClick={handleLogout} className="p-2 hover:bg-accent rounded-lg transition-colors">
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="bg-card border-b border-border p-4 flex items-center justify-between">
          <button onClick={() => setSidebarOpen(!sidebarOpen)} className="p-2 hover:bg-accent rounded-lg">
            {sidebarOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
          <div className="text-sm text-muted-foreground">
            {new Date().toLocaleDateString('ar-SA', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
          </div>
        </header>
        <main className="flex-1 overflow-auto p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
