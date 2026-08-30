import React, { useState, useEffect } from 'react';
import { Routes, Route, Link, Outlet, useNavigate, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, FileText, MessageSquare, Bot, BarChart3, 
  Settings, LogOut, Menu, X, Plus, Upload, Trash2, Copy, ExternalLink 
} from 'lucide-react';
import { authAPI, dashboardAPI, documentAPI, conversationAPI, chatbotAPI, businessAPI } from '../services/api';

const Dashboard = () => {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [user, setUser] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [profileRes, statsRes] = await Promise.all([
        authAPI.getProfile(),
        dashboardAPI.getStats()
      ]);
      setUser(profileRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
      if (error.response?.status === 401) {
        handleLogout();
      }
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await authAPI.logout();
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      navigate('/login');
    }
  };

  const navigation = [
    { name: 'Overview', href: '/dashboard/overview', icon: LayoutDashboard },
    { name: 'Documents', href: '/dashboard/documents', icon: FileText },
    { name: 'Conversations', href: '/dashboard/conversations', icon: MessageSquare },
    { name: 'Chatbot', href: '/dashboard/chatbot', icon: Bot },
    { name: 'AI Usage', href: '/dashboard/usage', icon: BarChart3 },
    { name: 'Integration', href: '/dashboard/integration', icon: ExternalLink },
    { name: 'Settings', href: '/dashboard/settings', icon: Settings },
  ];

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="text-slate-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Sidebar */}
      <div className={`fixed inset-y-0 left-0 z-50 w-64 bg-white border-r border-slate-200 transform ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'} transition-transform duration-300 ease-in-out lg:translate-x-0`}>
        <div className="flex flex-col h-full">
          <div className="flex items-center justify-between p-6 border-b border-slate-200">
            <Link to="/dashboard" className="flex items-center space-x-2">
              <Bot className="h-8 w-8 text-blue-600" />
              <span className="text-xl font-bold text-slate-900">RAGBot</span>
            </Link>
            <button 
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden text-slate-500 hover:text-slate-700"
            >
              <X className="h-6 w-6" />
            </button>
          </div>

          <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
            {navigation.map((item) => {
              const isActive = location.pathname === item.href || location.pathname.startsWith(item.href + '/');
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={`flex items-center space-x-3 px-4 py-3 rounded-lg transition ${
                    isActive 
                      ? 'bg-blue-50 text-blue-700' 
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  <item.icon className="h-5 w-5" />
                  <span className="font-medium">{item.name}</span>
                </Link>
              );
            })}
          </nav>

          <div className="p-4 border-t border-slate-200">
            <button
              onClick={handleLogout}
              className="flex items-center space-x-3 w-full px-4 py-3 text-slate-600 hover:bg-red-50 hover:text-red-700 rounded-lg transition"
            >
              <LogOut className="h-5 w-5" />
              <span className="font-medium">Logout</span>
            </button>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <div className="bg-white border-b border-slate-200 px-6 py-4">
          <div className="flex items-center justify-between">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden text-slate-600 hover:text-slate-900"
            >
              <Menu className="h-6 w-6" />
            </button>
            <div className="flex items-center space-x-4">
              <div className="text-right">
                <div className="font-medium text-slate-900">{user?.first_name} {user?.last_name}</div>
                <div className="text-sm text-slate-500">{user?.email}</div>
              </div>
              <div className="h-10 w-10 bg-blue-100 rounded-full flex items-center justify-center">
                <span className="text-blue-700 font-semibold">
                  {user?.first_name?.[0]}{user?.last_name?.[0]}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Page content */}
        <div className="p-6">
          <Routes>
            <Route path="/" element={<Overview stats={stats} refreshStats={fetchData} />} />
            <Route path="overview" element={<Overview stats={stats} refreshStats={fetchData} />} />
            <Route path="documents" element={<Documents refreshStats={fetchData} />} />
            <Route path="conversations" element={<Conversations />} />
            <Route path="chatbot" element={<ChatbotConfig />} />
            <Route path="usage" element={<AIUsage />} />
            <Route path="integration" element={<Integration business={stats?.business} />} />
            <Route path="settings" element={<SettingsPage user={user} />} />
          </Routes>
        </div>
      </div>
    </div>
  );
};

// Overview Component
const Overview = ({ stats, refreshStats }) => {
  if (!stats) return <div>Loading stats...</div>;

  const statCards = [
    { label: 'Total Documents', value: stats.stats.total_documents, color: 'blue' },
    { label: 'Processed Documents', value: stats.stats.processed_documents, color: 'green' },
    { label: 'Total Conversations', value: stats.stats.total_conversations, color: 'purple' },
    { label: 'AI Requests', value: stats.stats.total_ai_requests, color: 'orange' },
  ];

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Dashboard Overview</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {statCards.map((card) => (
          <div key={card.label} className="bg-white rounded-xl p-6 border border-slate-200">
            <div className="text-sm font-medium text-slate-600 mb-2">{card.label}</div>
            <div className="text-3xl font-bold text-slate-900">{card.value}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-6 border border-slate-200">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">Token Usage</h2>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-slate-600">Monthly Tokens</span>
                <span className="font-medium text-slate-900">{stats.stats.monthly_tokens.toLocaleString()} / {stats.business.max_tokens_per_month.toLocaleString()}</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-2">
                <div 
                  className="bg-blue-600 h-2 rounded-full" 
                  style={{ width: `${Math.min((stats.stats.monthly_tokens / stats.business.max_tokens_per_month) * 100, 100)}%` }}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4 pt-4">
              <div>
                <div className="text-sm text-slate-600">Input Tokens</div>
                <div className="text-xl font-bold text-slate-900">{stats.stats.input_tokens.toLocaleString()}</div>
              </div>
              <div>
                <div className="text-sm text-slate-600">Output Tokens</div>
                <div className="text-xl font-bold text-slate-900">{stats.stats.output_tokens.toLocaleString()}</div>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 border border-slate-200">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">Recent Conversations</h2>
          <div className="space-y-3">
            {stats.recent_conversations.length === 0 ? (
              <p className="text-slate-500 text-sm">No conversations yet</p>
            ) : (
              stats.recent_conversations.map((conv) => (
                <div key={conv.id} className="p-3 bg-slate-50 rounded-lg">
                  <div className="text-sm font-medium text-slate-900 truncate">{conv.question}</div>
                  <div className="text-xs text-slate-500 mt-1">{new Date(conv.created_at).toLocaleString()}</div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// Documents Component
const Documents = ({ refreshStats }) => {
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState(null);

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await documentAPI.list();
      setDocuments(response.data.documents || []);
    } catch (error) {
      console.error('Error fetching documents:', error);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('uploaded_file', file);
    formData.append('title', file.name);
    formData.append('business', '');

    try {
      await documentAPI.upload(formData);
      setFile(null);
      fetchDocuments();
      refreshStats();
    } catch (error) {
      console.error('Error uploading document:', error);
      alert('Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (documentId) => {
    if (!confirm('Are you sure you want to delete this document?')) return;

    try {
      await documentAPI.delete(documentId);
      fetchDocuments();
      refreshStats();
    } catch (error) {
      console.error('Error deleting document:', error);
      alert('Delete failed');
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Knowledge Base</h1>

      <div className="bg-white rounded-xl p-6 border border-slate-200 mb-6">
        <form onSubmit={handleUpload} className="flex items-center space-x-4">
          <input
            type="file"
            onChange={(e) => setFile(e.target.files[0])}
            className="flex-1"
            accept=".pdf,.doc,.docx,.txt"
          />
          <button
            type="submit"
            disabled={!file || uploading}
            className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition disabled:opacity-50 flex items-center"
          >
            {uploading ? 'Uploading...' : <><Upload className="h-4 w-4 mr-2" /> Upload</>}
          </button>
        </form>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-slate-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Document</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Status</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">Uploaded</th>
              <th className="px-6 py-3 text-right text-xs font-medium text-slate-500 uppercase tracking-wider">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {documents.length === 0 ? (
              <tr>
                <td colSpan="4" className="px-6 py-12 text-center text-slate-500">
                  No documents uploaded yet
                </td>
              </tr>
            ) : (
              documents.map((doc) => (
                <tr key={doc.id}>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm font-medium text-slate-900">{doc.title}</div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                      doc.processing_status === 'completed' ? 'bg-green-100 text-green-700' :
                      doc.processing_status === 'processing' ? 'bg-yellow-100 text-yellow-700' :
                      doc.processing_status === 'failed' ? 'bg-red-100 text-red-700' :
                      'bg-slate-100 text-slate-700'
                    }`}>
                      {doc.processing_status}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-500">
                    {new Date(doc.uploaded_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right">
                    <button
                      onClick={() => handleDelete(doc.id)}
                      className="text-red-600 hover:text-red-700"
                    >
                      <Trash2 className="h-5 w-5" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// Conversations Component
const Conversations = () => {
  const [conversations, setConversations] = useState([]);
  const [selectedConversation, setSelectedConversation] = useState(null);

  useEffect(() => {
    fetchConversations();
  }, []);

  const fetchConversations = async () => {
    try {
      const response = await conversationAPI.list();
      setConversations(response.data.conversations || []);
    } catch (error) {
      console.error('Error fetching conversations:', error);
    }
  };

  const fetchConversationDetail = async (id) => {
    try {
      const response = await conversationAPI.get(id);
      setSelectedConversation(response.data);
    } catch (error) {
      console.error('Error fetching conversation:', error);
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Conversations</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="p-4 border-b border-slate-200">
            <h2 className="font-semibold text-slate-900">All Conversations</h2>
          </div>
          <div className="divide-y divide-slate-200 max-h-96 overflow-y-auto">
            {conversations.length === 0 ? (
              <div className="p-12 text-center text-slate-500">No conversations yet</div>
            ) : (
              conversations.map((conv) => (
                <div
                  key={conv.id}
                  onClick={() => fetchConversationDetail(conv.id)}
                  className="p-4 hover:bg-slate-50 cursor-pointer transition"
                >
                  <div className="text-sm font-medium text-slate-900 truncate">{conv.question}</div>
                  <div className="text-xs text-slate-500 mt-1">{new Date(conv.created_at).toLocaleString()}</div>
                </div>
              ))
            )}
          </div>
        </div>

        {selectedConversation && (
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="font-semibold text-slate-900 mb-4">Conversation Details</h2>
            <div className="space-y-4">
              {selectedConversation.messages?.map((msg) => (
                <div key={msg.id} className={`p-4 rounded-lg ${
                  msg.role === 'user' ? 'bg-blue-50 ml-8' : 'bg-slate-50 mr-8'
                }`}>
                  <div className="text-xs font-medium text-slate-500 uppercase mb-1">{msg.role}</div>
                  <div className="text-sm text-slate-900">{msg.content}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Chatbot Config Component
const ChatbotConfig = () => {
  const [chatbots, setChatbots] = useState([]);
  const [editingChatbot, setEditingChatbot] = useState(null);
  const [showForm, setShowForm] = useState(false);

  useEffect(() => {
    fetchChatbots();
  }, []);

  const fetchChatbots = async () => {
    try {
      const response = await chatbotAPI.list();
      setChatbots(response.data || []);
    } catch (error) {
      console.error('Error fetching chatbots:', error);
    }
  };

  const handleSave = async (data) => {
    try {
      if (editingChatbot) {
        await chatbotAPI.update(editingChatbot.id, data);
      } else {
        await chatbotAPI.create(data);
      }
      setShowForm(false);
      setEditingChatbot(null);
      fetchChatbots();
    } catch (error) {
      console.error('Error saving chatbot:', error);
      alert('Save failed');
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this chatbot?')) return;
    try {
      await chatbotAPI.delete(id);
      fetchChatbots();
    } catch (error) {
      console.error('Error deleting chatbot:', error);
      alert('Delete failed');
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Chatbot Configuration</h1>
        <button
          onClick={() => { setEditingChatbot(null); setShowForm(true); }}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition flex items-center"
        >
          <Plus className="h-4 w-4 mr-2" /> New Chatbot
        </button>
      </div>

      {showForm && (
        <ChatbotForm
          chatbot={editingChatbot}
          onSave={handleSave}
          onCancel={() => { setShowForm(false); setEditingChatbot(null); }}
        />
      )}

      <div className="grid gap-4">
        {chatbots.map((chatbot) => (
          <div key={chatbot.id} className="bg-white rounded-xl p-6 border border-slate-200">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold text-slate-900">{chatbot.name}</h3>
                <p className="text-sm text-slate-600 mt-1">{chatbot.description || 'No description'}</p>
                <div className="mt-2 text-xs text-slate-500">
                  Model: {chatbot.model} | Temperature: {chatbot.temperature}
                </div>
              </div>
              <div className="flex space-x-2">
                <button
                  onClick={() => { setEditingChatbot(chatbot); setShowForm(true); }}
                  className="text-blue-600 hover:text-blue-700 px-3 py-1"
                >
                  Edit
                </button>
                <button
                  onClick={() => handleDelete(chatbot.id)}
                  className="text-red-600 hover:text-red-700 px-3 py-1"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

const ChatbotForm = ({ chatbot, onSave, onCancel }) => {
  const [formData, setFormData] = useState(chatbot || {
    name: '',
    description: '',
    welcome_message: 'Hello! How can I help you today?',
    system_instructions: 'You are a helpful assistant for question answering over business documents.',
    fallback_response: 'I\'m sorry, I couldn\'t find information about that in the documents.',
    model: 'gpt-4o-mini',
    temperature: 0.0,
    max_response_length: 1000,
    show_sources: true,
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <div className="bg-white rounded-xl p-6 border border-slate-200 mb-6">
      <h2 className="text-lg font-semibold text-slate-900 mb-4">
        {chatbot ? 'Edit Chatbot' : 'New Chatbot'}
      </h2>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Name</label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Description</label>
          <textarea
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
            rows={2}
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Welcome Message</label>
          <textarea
            value={formData.welcome_message}
            onChange={(e) => setFormData({ ...formData, welcome_message: e.target.value })}
            className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
            rows={2}
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">System Instructions</label>
          <textarea
            value={formData.system_instructions}
            onChange={(e) => setFormData({ ...formData, system_instructions: e.target.value })}
            className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
            rows={4}
          />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Model</label>
            <select
              value={formData.model}
              onChange={(e) => setFormData({ ...formData, model: e.target.value })}
              className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
            >
              <option value="gpt-4o-mini">GPT-4o Mini</option>
              <option value="gpt-4">GPT-4</option>
              <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Temperature</label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="2"
              value={formData.temperature}
              onChange={(e) => setFormData({ ...formData, temperature: parseFloat(e.target.value) })}
              className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
            />
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            id="show_sources"
            checked={formData.show_sources}
            onChange={(e) => setFormData({ ...formData, show_sources: e.target.checked })}
            className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
          />
          <label htmlFor="show_sources" className="text-sm text-slate-700">Show sources in responses</label>
        </div>
        <div className="flex space-x-3">
          <button
            type="submit"
            className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition"
          >
            Save
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="bg-slate-100 text-slate-700 px-6 py-2 rounded-lg hover:bg-slate-200 transition"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
};

// AI Usage Component
const AIUsage = () => {
  const [usage, setUsage] = useState(null);
  const [days, setDays] = useState(30);

  useEffect(() => {
    fetchUsage();
  }, [days]);

  const fetchUsage = async () => {
    try {
      const response = await dashboardAPI.getUsage(days);
      setUsage(response.data);
    } catch (error) {
      console.error('Error fetching usage:', error);
    }
  };

  if (!usage) return <div>Loading usage data...</div>;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-900">AI Usage Analytics</h1>
        <select
          value={days}
          onChange={(e) => setDays(parseInt(e.target.value))}
          className="px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
        >
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
        </select>
      </div>

      <div className="bg-white rounded-xl p-6 border border-slate-200 mb-6">
        <h2 className="font-semibold text-slate-900 mb-4">Usage by Model</h2>
        <div className="space-y-3">
          {usage.usage_by_model.map((item) => (
            <div key={item.model} className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
              <div>
                <div className="font-medium text-slate-900">{item.model}</div>
                <div className="text-sm text-slate-500">{item.requests} requests</div>
              </div>
              <div className="text-right">
                <div className="font-medium text-slate-900">{item.total_tokens?.toLocaleString()} tokens</div>
                <div className="text-sm text-slate-500">
                  {item.input_tokens?.toLocaleString()} in / {item.output_tokens?.toLocaleString()} out
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// Integration Component
const Integration = ({ business }) => {
  const [snippet, setSnippet] = useState(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (business) {
      fetchSnippet();
    }
  }, [business]);

  const fetchSnippet = async () => {
    try {
      const response = await businessAPI.getWidgetSnippet();
      setSnippet(response.data.script_tag);
    } catch (error) {
      console.error('Error fetching snippet:', error);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(snippet);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Integration</h1>

      <div className="bg-white rounded-xl p-6 border border-slate-200 mb-6">
        <h2 className="font-semibold text-slate-900 mb-4">Embed Chatbot</h2>
        <p className="text-slate-600 mb-4">
          Copy this snippet and paste it into your website's HTML to embed the chatbot.
        </p>
        
        {snippet ? (
          <div className="relative">
            <pre className="bg-slate-900 text-slate-100 p-4 rounded-lg overflow-x-auto text-sm">
              {snippet}
            </pre>
            <button
              onClick={copyToClipboard}
              className="absolute top-2 right-2 bg-slate-700 text-white px-3 py-1 rounded hover:bg-slate-600 transition flex items-center"
            >
              {copied ? 'Copied!' : <><Copy className="h-4 w-4 mr-1" /> Copy</>}
            </button>
          </div>
        ) : (
          <div className="text-slate-500">Loading snippet...</div>
        )}
      </div>

      <div className="bg-white rounded-xl p-6 border border-slate-200">
        <h2 className="font-semibold text-slate-900 mb-4">API Information</h2>
        <div className="space-y-3">
          <div>
            <label className="text-sm font-medium text-slate-700">Business ID</label>
            <div className="text-slate-900 font-mono">{business?.id}</div>
          </div>
          <div>
            <label className="text-sm font-medium text-slate-700">API Key</label>
            <div className="text-slate-900 font-mono">{business?.api_key}</div>
          </div>
          {business?.chatbot_id && (
            <div>
              <label className="text-sm font-medium text-slate-700">Chatbot Public Key</label>
              <div className="text-slate-900 font-mono">{business?.chatbot_name}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// Settings Component
const SettingsPage = ({ user }) => {
  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Settings</h1>

      <div className="bg-white rounded-xl p-6 border border-slate-200">
        <h2 className="font-semibold text-slate-900 mb-4">Account Information</h2>
        <div className="space-y-4">
          <div>
            <label className="text-sm font-medium text-slate-700">Name</label>
            <div className="text-slate-900">{user?.first_name} {user?.last_name}</div>
          </div>
          <div>
            <label className="text-sm font-medium text-slate-700">Email</label>
            <div className="text-slate-900">{user?.email}</div>
          </div>
          <div>
            <label className="text-sm font-medium text-slate-700">Role</label>
            <div className="text-slate-900 capitalize">{user?.role}</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
