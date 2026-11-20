import { useAuth } from '../context/AuthContext';
import { api } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { Alert } from '../components/ui/Alert';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { StatCard } from '../components/ui/StatCard';
import {
  Badge,
  Chargement,
  InfoLigne,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from '../components/ui';
import { RISK_LABELS, TEXT_TYPE_LABELS, label, varianteRisque } from '../lib/labels';
import {
  formatDate,
  formatDateHeure,
  formatEntier,
  formatNombre,
  formatPourcentage,
  formatTexte,
  NON_DISPONIBLE,
} from '../lib/format';
import type { AnalystDashboard, AdminDashboard, ClientDashboard } from '../types';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const COULEURS_PALETTE = ['#4f46e5', '#0ea5e9', '#8b5cf6', '#f59e0b', '#10b981', '#ef4444'];

/**
 * Tableau de bord : la vue dépend du rôle de l'utilisateur connecté.
 * - ADMIN  : `/dashboards/admin`
 * - ANALYST: `/dashboards/analyst`
 * - CLIENT : `/dashboards/client` (via l'espace client, sans score de risque)
 */
export function TableauDeBord() {
  const { utilisateur } = useAuth();

  if (utilisateur?.role === 'ADMIN') return <TableauBordAdmin />;
  if (utilisateur?.role === 'ANALYST') return <TableauBordAnalyste />;
  return <TableauBordClient />;
}

// --------------------------------------------------------------------
// Vue analyste
// --------------------------------------------------------------------
function TableauBordAnalyste() {
  const { donnees, chargement, erreur } = useAsync<AnalystDashboard>(
    () => api.analystDashboard(),
    [],
  );

  if (chargement) return <Chargement />;
  if (erreur) return <Alert variant="error" title="Chargement impossible">{erreur}</Alert>;
  if (!donnees) return <EmptyState titre="Aucune donnée disponible" />;

  const { predictions_over_time, risk_distribution, recent_predictions } = donnees;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Clients" valeur={formatEntier(donnees.total_customers)} accent="indigo" />
        <StatCard
          label="Clients avec textes"
          valeur={formatEntier(donnees.customers_with_texts)}
        />
        <StatCard label="Prédictions" valeur={formatEntier(donnees.total_predictions)} />
        <StatCard
          label="Taux de churn prédit"
          valeur={formatPourcentage(donnees.predicted_churn_rate)}
          accent="rouge"
        />
        <StatCard label="Risque élevé" valeur={formatEntier(donnees.high_risk_count)} accent="rouge" />
        <StatCard label="Risque moyen" valeur={formatEntier(donnees.medium_risk_count)} accent="ambre" />
        <StatCard label="Risque faible" valeur={formatEntier(donnees.low_risk_count)} accent="vert" />
        <StatCard label="Modèles entraînés" valeur={formatEntier(donnees.trained_models)} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Évolution des prédictions (14 derniers jours)</CardTitle>
          </CardHeader>
          <CardContent>
            {predictions_over_time.length === 0 ? (
              <EmptyState
                titre="Aucune donnée disponible"
                description="Aucune prédiction n'a été enregistrée sur la période."
              />
            ) : (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={predictions_over_time} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip
                      formatter={(value: number) => formatEntier(value)}
                      labelFormatter={(value: string) => `Le ${formatDate(value)}`}
                    />
                    <Legend />
                    <Line type="monotone" dataKey="predictions" name="Prédictions" stroke="#4f46e5" strokeWidth={2} />
                    <Line type="monotone" dataKey="high_risk" name="Risque élevé" stroke="#ef4444" strokeWidth={2} />
                    <Line type="monotone" dataKey="medium_risk" name="Risque moyen" stroke="#f59e0b" strokeWidth={2} />
                    <Line type="monotone" dataKey="low_risk" name="Risque faible" stroke="#10b981" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Répartition par niveau de risque</CardTitle>
          </CardHeader>
          <CardContent>
            {risk_distribution.length === 0 ? (
              <EmptyState titre="Aucune donnée disponible" />
            ) : (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={risk_distribution}
                      dataKey="value"
                      nameKey="label"
                      innerRadius={50}
                      outerRadius={90}
                      paddingAngle={2}
                    >
                      {risk_distribution.map((item, index) => (
                        <Cell
                          key={item.label}
                          fill={COULEURS_PALETTE[index % COULEURS_PALETTE.length]}
                        />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value: number) => formatEntier(value)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Prédictions récentes</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {recent_predictions.length === 0 ? (
            <div className="p-5">
              <EmptyState
                titre="Aucune prédiction"
                description="Lancez une prédiction depuis l'onglet « Prédictions »."
              />
            </div>
          ) : (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Client</TableHeaderCell>
                  <TableHeaderCell>Score de fusion</TableHeaderCell>
                  <TableHeaderCell>Niveau de risque</TableHeaderCell>
                  <TableHeaderCell>Date</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {recent_predictions.map((item) => (
                  <TableRow key={item.prediction_id}>
                    <TableCell className="font-medium text-slate-800">{item.customer_id}</TableCell>
                    <TableCell>{formatPourcentage(item.fusion_probability, 1)}</TableCell>
                    <TableCell>
                      <Badge variant={varianteRisque(item.risk_level)}>
                        {label(RISK_LABELS, item.risk_level)}
                      </Badge>
                    </TableCell>
                    <TableCell>{formatDateHeure(item.created_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        <ResumeModele titre="Modèle ML actif" modele={donnees.ml_model} />
        <ResumeModele titre="Modèle DL actif" modele={donnees.dl_model} />
        <ResumeModele titre="Modèle de fusion actif" modele={donnees.fusion_model} />
      </div>
    </div>
  );
}

function ResumeModele({
  titre,
  modele,
}: {
  titre: string;
  modele: AnalystDashboard['ml_model'];
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{titre}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {!modele ? (
          <p className="text-slate-500">Aucun modèle actif.</p>
        ) : (
          <>
            <p className="font-medium text-slate-800">{modele.name}</p>
            <dl className="space-y-1 text-slate-600">
              <InfoLigne label="Algorithme" valeur={formatTexte(modele.algorithm)} />
              <InfoLigne label="Version" valeur={formatTexte(modele.version)} />
              <InfoLigne label="Créé le" valeur={formatDateHeure(modele.created_at)} />
            </dl>
          </>
        )}
      </CardContent>
    </Card>
  );
}

// --------------------------------------------------------------------
// Vue administrateur
// --------------------------------------------------------------------
function TableauBordAdmin() {
  const { donnees, chargement, erreur } = useAsync<AdminDashboard>(() => api.adminDashboard(), []);

  if (chargement) return <Chargement />;
  if (erreur) return <Alert variant="error" title="Chargement impossible">{erreur}</Alert>;
  if (!donnees) return <EmptyState titre="Aucune donnée disponible" />;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Utilisateurs" valeur={formatEntier(donnees.total_users)} accent="indigo" />
        <StatCard label="Comptes actifs" valeur={formatEntier(donnees.active_users)} accent="vert" />
        <StatCard label="Jeux de données" valeur={formatEntier(donnees.total_datasets)} />
        <StatCard label="Modèles" valeur={formatEntier(donnees.total_models)} />
        <StatCard label="Prédictions" valeur={formatEntier(donnees.total_predictions)} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Utilisateurs par rôle</CardTitle>
          </CardHeader>
          <CardContent>
            {donnees.users_by_role.length === 0 ? (
              <EmptyState titre="Aucune donnée disponible" />
            ) : (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={donnees.users_by_role} dataKey="value" nameKey="label" outerRadius={80}>
                      {donnees.users_by_role.map((item, index) => (
                        <Cell key={item.label} fill={COULEURS_PALETTE[index % COULEURS_PALETTE.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value: number) => formatEntier(value)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Jeux de données par type</CardTitle>
          </CardHeader>
          <CardContent>
            {donnees.datasets_by_type.length === 0 ? (
              <EmptyState titre="Aucune donnée disponible" />
            ) : (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={donnees.datasets_by_type}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(value: number) => formatEntier(value)} />
                    <Bar dataKey="value" name="Jeux de données" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Modèles par approche</CardTitle>
          </CardHeader>
          <CardContent>
            {donnees.models_by_type.length === 0 ? (
              <EmptyState titre="Aucun modèle entraîné" />
            ) : (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={donnees.models_by_type}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(value: number) => formatEntier(value)} />
                    <Bar dataKey="value" name="Modèles" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Journal d'audit récent</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {donnees.recent_audit_logs.length === 0 ? (
            <div className="p-5">
              <EmptyState titre="Aucune donnée disponible" />
            </div>
          ) : (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Action</TableHeaderCell>
                  <TableHeaderCell>Description</TableHeaderCell>
                  <TableHeaderCell>Date</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {donnees.recent_audit_logs.map((entree) => (
                  <TableRow key={entree.id}>
                    <TableCell className="font-medium text-slate-800">{entree.action}</TableCell>
                    <TableCell>{entree.description}</TableCell>
                    <TableCell>{formatDateHeure(entree.created_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

// --------------------------------------------------------------------
// Vue client (sans score ni probabilité)
// --------------------------------------------------------------------
function TableauBordClient() {
  const { donnees, chargement, erreur } = useAsync<ClientDashboard>(() => api.clientDashboard(), []);

  if (chargement) return <Chargement />;
  if (erreur) return <Alert variant="error" title="Chargement impossible">{erreur}</Alert>;
  if (!donnees) return <EmptyState titre="Aucune donnée disponible" />;

  const souscription = donnees.subscription;

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Bonjour {donnees.full_name}</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-slate-600">
          <p>
            Identifiant client : <span className="font-medium text-slate-800">{formatTexte(donnees.customer_id)}</span>
          </p>
          <p className="mt-1">
            Nombre de retours soumis : <span className="font-medium text-slate-800">{formatEntier(donnees.text_count)}</span>
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Mon abonnement</CardTitle>
        </CardHeader>
        <CardContent>
          {!souscription ? (
            <EmptyState
              titre="Aucune donnée disponible"
              description="Aucun profil client n'est associé à votre compte."
            />
          ) : (
            <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
              <InfoLigne label="Contrat" valeur={formatTexte(souscription.contrat)} />
              <InfoLigne label="Moyen de paiement" valeur={formatTexte(souscription.moyen_de_paiement)} />
              <InfoLigne label="Service internet" valeur={formatTexte(souscription.service_internet)} />
              <InfoLigne
                label="Ancienneté"
                valeur={
                  souscription.anciennete_mois === null
                    ? NON_DISPONIBLE
                    : `${formatNombre(souscription.anciennete_mois, 0)} mois`
                }
              />
              <InfoLigne
                label="Facture mensuelle"
                valeur={
                  souscription.facture_mensuelle === null
                    ? NON_DISPONIBLE
                    : `${formatNombre(souscription.facture_mensuelle, 2)} €`
                }
              />
              <InfoLigne
                label="Facture totale"
                valeur={
                  souscription.facture_totale === null
                    ? NON_DISPONIBLE
                    : `${formatNombre(souscription.facture_totale, 2)} €`
                }
              />
              <InfoLigne
                label="Réclamations"
                valeur={formatEntier(souscription.nombre_de_reclamations)}
              />
            </dl>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Mes derniers retours</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {donnees.recent_texts.length === 0 ? (
            <div className="p-5">
              <EmptyState
                titre="Aucun retour"
                description="Vous pouvez soumettre un avis depuis l'espace client."
              />
            </div>
          ) : (
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Type</TableHeaderCell>
                  <TableHeaderCell>Contenu</TableHeaderCell>
                  <TableHeaderCell>Date</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {donnees.recent_texts.map((texte) => (
                  <TableRow key={texte.id}>
                    <TableCell>
                      <Badge variant="info">{label(TEXT_TYPE_LABELS, texte.text_type)}</Badge>
                    </TableCell>
                    <TableCell className="max-w-md truncate">{texte.text_content}</TableCell>
                    <TableCell>{formatDateHeure(texte.created_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
