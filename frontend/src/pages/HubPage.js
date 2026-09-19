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
      iconBg: 'bg-blue-100',
      iconText: 'text-blue-600',
    },
    {
      title: 'Logs',
      description: 'View real-time container logs with Dozzle',
      href: 'http://localhost:8081',
      external: true,
      icon: '📜',
      iconBg: 'bg-green-100',
      iconText: 'text-green-600',
    },
    {
      title: 'Live Extract Viewer',
      description: 'Inspect DocStrange extractions and field status',
      href: '/admin',
      icon: '🔍',
      iconBg: 'bg-purple-100',
      iconText: 'text-purple-600',
    },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Hub Landing Page</h1>
            </div>
          </div>
        </div>
      </div>

      {/* Launcher */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">Choose a tool</h2>
        <p className="text-gray-600 mb-10">Select where you'd like to go.</p>

        <div className="grid md:grid-cols-3 gap-8">
          {links.map((link) => (
            <a
              key={link.title}
              href={link.href}
              onClick={(e) => {
                if (!link.external) {
                  e.preventDefault();
                  navigate(link.href);
                }
              }}
              className="group p-8 border rounded-xl shadow hover:shadow-lg transition bg-white cursor-pointer"
            >
              <div
                className={`mx-auto mb-4 w-16 h-16 ${link.iconBg} rounded-full flex items-center justify-center`}
              >
                <span className={`text-3xl ${link.iconText}`}>{link.icon}</span>
              </div>
              <h3 className="text-2xl font-semibold mb-2 text-gray-900 group-hover:text-blue-700">
                {link.title}
              </h3>
              <p className="text-gray-600">{link.description}</p>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
};

export default HubPage;