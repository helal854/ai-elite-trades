import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'AI Elite Trades - لوحة التحكم',
  description: 'Admin Dashboard for AI Elite Trades Platform',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ar" dir="rtl">
      <body className="dark bg-background text-foreground">{children}</body>
    </html>
  );
}
