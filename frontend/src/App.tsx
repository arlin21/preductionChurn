import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { NotificationProvider } from './context/NotificationContext';
import { AppLayout } from './components/layout/AppLayout';
import { ProtectedRoute } from './components/layout/ProtectedRoute';

import { Connexion } from './pages/Connexion';
import { TableauDeBord } from './pages/TableauDeBord';
import { JeuxDeDonnees } from './pages/JeuxDeDonnees';
import { Modeles } from './pages/Modeles';
import { Predictions } from './pages/Predictions';
import { ClientsARisque } from './pages/ClientsARisque';
import { Explications } from './pages/Explications';
import { Evaluation } from './pages/Evaluation';
import { Clients } from './pages/Clients';
import { Utilisateurs } from './pages/Utilisateurs';
import { EspaceClient } from './pages/EspaceClient';
import { NonAutorise } from './pages/NonAutorise';
import { Introuvable } from './pages/Introuvable';

/**
 * Routeur de l'application (routes en français).
 * Les routes analyste/admin sont regroupées sous la disposition principale ;
 * l'espace client et les pages d'erreur disposent de leur propre mise en page.
 */
export default function App() {
  return (
    <BrowserRouter>
      <NotificationProvider>
        <AuthProvider>
          <Routes>
          <Route path="/connexion" element={<Connexion />} />
          <Route path="/non-autorise" element={<NonAutorise />} />

          <Route
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/" element={<Navigate to="/tableau-de-bord" replace />} />
            <Route path="/tableau-de-bord" element={<TableauDeBord />} />

            <Route
              path="/espace-client"
              element={
                <ProtectedRoute roles={['CLIENT']}>
                  <EspaceClient />
                </ProtectedRoute>
              }
            />

            <Route
              path="/jeux-de-donnees"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <JeuxDeDonnees />
                </ProtectedRoute>
              }
            />
            <Route
              path="/modeles"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <Modeles />
                </ProtectedRoute>
              }
            />
            <Route
              path="/predictions"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <Predictions />
                </ProtectedRoute>
              }
            />
            <Route
              path="/clients-a-risque"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <ClientsARisque />
                </ProtectedRoute>
              }
            />
            <Route
              path="/explications"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <Explications />
                </ProtectedRoute>
              }
            />
            <Route
              path="/evaluation"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <Evaluation />
                </ProtectedRoute>
              }
            />
            <Route
              path="/clients"
              element={
                <ProtectedRoute roles={['ADMIN', 'ANALYST']}>
                  <Clients />
                </ProtectedRoute>
              }
            />
            <Route
              path="/utilisateurs"
              element={
                <ProtectedRoute roles={['ADMIN']}>
                  <Utilisateurs />
                </ProtectedRoute>
              }
            />
          </Route>

          <Route path="*" element={<Introuvable />} />
          </Routes>
        </AuthProvider>
      </NotificationProvider>
    </BrowserRouter>
  );
}
