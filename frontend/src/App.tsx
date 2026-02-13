import { Routes, Route, NavLink } from 'react-router-dom';
import {
  Newspaper,
  Search,
  Calendar,
  FileText,
  Settings,
  BarChart3,
  PlusCircle,
  Activity,
} from 'lucide-react';
import FeedPage from './pages/FeedPage';
import ItemDetailPage from './pages/ItemDetailPage';
import CalendarPage from './pages/CalendarPage';
import BriefingsPage from './pages/BriefingsPage';
import BriefingDetailPage from './pages/BriefingDetailPage';
import SourcesPage from './pages/SourcesPage';
import AnalyticsPage from './pages/AnalyticsPage';
import ManualEntryPage from './pages/ManualEntryPage';

export default function App() {
  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <h1>Altum Legal</h1>
          <p>Regulatory Tracker</p>
        </div>
        <nav>
          <NavLink to="/" end>
            <Newspaper size={16} /> Feed
          </NavLink>
          <NavLink to="/calendar">
            <Calendar size={16} /> Calendar
          </NavLink>
          <NavLink to="/briefings">
            <FileText size={16} /> Briefings
          </NavLink>
          <NavLink to="/analytics">
            <BarChart3 size={16} /> Analytics
          </NavLink>
          <NavLink to="/sources">
            <Settings size={16} /> Sources
          </NavLink>
          <NavLink to="/manual-entry">
            <PlusCircle size={16} /> Manual Entry
          </NavLink>
        </nav>
      </aside>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<FeedPage />} />
          <Route path="/items/:id" element={<ItemDetailPage />} />
          <Route path="/calendar" element={<CalendarPage />} />
          <Route path="/briefings" element={<BriefingsPage />} />
          <Route path="/briefings/:id" element={<BriefingDetailPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/sources" element={<SourcesPage />} />
          <Route path="/manual-entry" element={<ManualEntryPage />} />
        </Routes>
      </main>
    </div>
  );
}
