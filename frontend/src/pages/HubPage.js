import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

const HubPage = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const links = [
    {
      title: 'Application',
      description: 'Upload invoices, manage inventory, and export data',
      href: '/home',
      icon: '📊',
      gradient: 'from-blue-500 to-blue-600',
      iconBg: 'bg-blue-100',
      iconText: 'text-blue-600',
      accent: 'text-blue-600',
      arrow: '→',
    },
    {
      title: 'Logs',
      description: 'View real-time container logs with Dozzle',
      href: 'http://localhost:8081',
      external: true,
      icon: '📜',
      gradient: 'from-emerald-500 to-green-600',
      iconBg: 'bg-emerald-100',
      iconText: 'text-emerald-600',
      accent: 'text-emerald-600',
      arrow: '↗',
    },
    {
      title: 'Live Extract Viewer',
      description: 'Inspect DocStrange extractions and field status',
      href: '/admin',
      icon: '🔍',
      gradient: 'from-violet-500 to-purple-600',
      iconBg: 'bg-violet-100',
      iconText: 'text-violet-600',
      accent: 'text-violet-600',
      arrow: '→',
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-indigo-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md shadow-sm border-b border-gray-100 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center shadow-glow">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 font-display">Inventory Management</h1>
                <p className="text-xs text-gray-500">Command Center</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              {user && (
                <div className="hidden sm:flex items-center gap-2">
                  <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-semibold text-sm">
                    {(user.full_name || user.email || '?')[0].toUpperCase()}
                  </div>
                  <span className="text-sm text-gray-600 font-medium">{user.full_name || user.email}</span>
                </div>
              )}
              <button
                onClick={() => { logout(); navigate('/login'); }}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-red-50 hover:text-red-600 transition-all text-sm font-medium"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-8 text-center animate-slide-up">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-brand-50 text-brand-700 text-sm font-medium mb-6">
          <span className="w-2 h-2 rounded-full bg-brand-500 animate-pulse"></span>
          Welcome back{user?.full_name ? `, ${user.full_name.split(' ')[0]}` : ''} 👋
        </div>
        <h2 className="text-4xl md:text-5xl font-extrabold text-gray-900 font-display mb-4">
          What would you like to <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-600 to-violet-600">do today?</span>
        </h2>
        <p className="text-lg text-gray-500 max-w-2xl mx-auto">
          Choose a tool to get started. Everything you need is one click away.
        </p>
      </section>

      {/* Launcher Cards */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid md:grid-cols-3 gap-8">
          {links.map((link, i) => (
            <a
              key={link.title}
              href={link.href}
              onClick={(e) => {
                if (!link.external) {
                  e.preventDefault();
                  navigate(link.href);
                }
              }}
              style={{ animationDelay: `${i * 0.1}s` }}
              className="group relative p-8 rounded-2xl border border-gray-200 shadow-card hover:shadow-card-hover hover:-translate-y-1 transition-all duration-300 bg-white overflow-hidden cursor-pointer animate-slide-up"
            >
              {/* Top accent bar */}
              <div className={`absolute top-0 left-0 right-0 h-1.5 bg-gradient-to-r ${link.gradient} opacity-0 group-hover:opacity-100 transition-opacity`}></div>

              {/* Icon */}
              <div className={`mx-auto mb-5 w-20 h-20 ${link.iconBg} rounded-2xl flex items-center justify-center shadow-card group-hover:scale-110 transition-transform`}>
                <span className={`text-4xl ${link.iconText}`}>{link.icon}</span>
              </div>

              <h3 className="text-2xl font-bold mb-2 text-gray-900 font-display group-hover:text-brand-700">
                {link.title}
              </h3>
              <p className="text-gray-500 mb-4">{link.description}</p>

              <div className={`inline-flex items-center gap-2 ${link.accent} font-semibold text-sm group-hover:gap-3 transition-all`}>
                Open {link.title}
                <span className="text-lg">{link.arrow}</span>
              </div>
            </a>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 text-center">
        <p className="text-sm text-gray-400">
          Inventory Management System · v1.0
        </p>
      </footer>
    </div>
  );
};

export default HubPage;