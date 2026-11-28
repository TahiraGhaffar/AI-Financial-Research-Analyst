import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'AI Financial Research Analyst',
  description: 'Local-first agentic RAG financial research platform',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-slate-950 text-slate-100 min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
