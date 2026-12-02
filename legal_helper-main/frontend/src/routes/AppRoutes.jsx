import { Routes, Route } from "react-router-dom";

import PublicLayout from "../layouts/PublicLayout.jsx";
import DashboardLayout from "../layouts/DashboardLayout.jsx";
import ProtectedRoute from "./ProtectedRoute.jsx";
import AdminRoute from "./AdminRoute.jsx";

import Landing from "../pages/Landing.jsx";
import FAQ from "../pages/FAQ.jsx";
import Login from "../pages/Login.jsx";
import Register from "../pages/Register.jsx";
import ForgotPassword from "../pages/ForgotPassword.jsx";
import NotFound from "../pages/NotFound.jsx";

import Dashboard from "../pages/Dashboard.jsx";
import Chat from "../pages/Chat.jsx";
import Portals from "../pages/Portals.jsx";
import DocumentModernizer from "../pages/DocumentModernizer.jsx";
import History from "../pages/History.jsx";
import Bookmarks from "../pages/Bookmarks.jsx";
import Profile from "../pages/Profile.jsx";

import AdminDashboard from "../pages/admin/AdminDashboard.jsx";
import AdminLegalInfo from "../pages/admin/AdminLegalInfo.jsx";
import AdminPortals from "../pages/admin/AdminPortals.jsx";

export default function AppRoutes() {
  return (
    <Routes>
      {/* Public marketing pages */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Landing />} />
        <Route path="/faq" element={<FAQ />} />
      </Route>

      {/* Auth (no chrome) */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />

      {/* Authenticated app */}
      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/chat/:id" element={<Chat />} />
          <Route path="/portals" element={<Portals />} />
          <Route path="/documents" element={<DocumentModernizer />} />
          <Route path="/history" element={<History />} />
          <Route path="/bookmarks" element={<Bookmarks />} />
          <Route path="/profile" element={<Profile />} />
        </Route>
      </Route>

      {/* Admin */}
      <Route element={<AdminRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/legal-information" element={<AdminLegalInfo />} />
          <Route path="/admin/portals" element={<AdminPortals />} />
        </Route>
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
