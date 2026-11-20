import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { Alert } from '../components/ui/Alert';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { EmptyState } from '../components/ui/EmptyState';
import { InfoLigne } from '../components/ui/InfoLigne';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { Tabs } from '../components/ui/Tabs';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from '../components/ui/Table';
import { DIRECTION_LABELS, ML_ALGORITHM_LABELS, label } from '../lib/labels';
import { formatNombre, formatTexte, NON_DISPONIBLE } from '../lib/format';
import type { Explanation, ExplanationSet } from '../types';

/** Explicabilité : importance globale des variables et contributions par prédiction. */
export function Explications() {
  const [onglet, setOnglet] = useState('globale');

  return (
    <div className="space-y-6">
      <Tabs
        items={[
          { key: 'globale', label: 'Importance globale' },
          { key: 'prediction', label: 'Explication d\u2019une prédiction' },
        ]}
        value={onglet}
        onChange={setOnglet}
      />

      {onglet === 'globale' && <ImportanceGlobale />}
      {onglet === 'prediction' && <ExplicationPrediction />}
    </div>
  );
}

function ImportanceGlobale() {
  const donneesAsync = useAsync(() => api.globalImportance(200), []);

  if (donneesAsync.chargement) return <Chargement />;
  if (donneesAsync.erreur) {
    return <Alert variant="error" title="Calcul impossible">{donneesAsync.erreur}</Alert>;
  }
  if (!donneesAsync.donnees) return <EmptyState titre="Aucune donnée disponible" />;

  const { model_id, algorithm, version, method, features } = donneesAsync.donnees;
  const classement = [...features].sort((a, b) => b.importance - a.importance).slice(0, 15);

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Modèle analysé</CardTitle>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <InfoLigne label="Modèle n°" valeur={String(model_id)} />
            <InfoLigne label="Algorithme" valeur={label(ML_ALGORITHM_LABELS, algorithm)} />
            <InfoLigne label="Version" valeur={formatTexte(version)} />
            <InfoLigne label="Méthode" valeur={formatTexte(method)} />
          </dl>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Importance des variables (15 premières)</CardTitle>
        </CardHeader>
        <CardContent>
          {classement.length === 0 ? (
            <EmptyState titre="Aucune variable disponible" />
          ) : (
            <div className="h-96">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={classement}
                  layout="vertical"
                  margin={{ top: 8, right: 24, bottom: 8, left: 40 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fontSize: 12 }} />
                  <YAxis
                    type="category"
                    dataKey="feature"
                    width={160}
                    tick={{ fontSize: 12 }}
                  />
                  <Tooltip
                    formatter={(value: unknown): [string, string] => [
                      formatNombre(Number(value), 4),
                      'Importance',
                    ]}
                  />
                  <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
                    {classement.map((entree, index) => (
                      <Cell key={entree.feature} fill={index < 3 ? '#4f46e5' : '#a5b4fc'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function ExplicationPrediction() {
  const [identifiant, setIdentifiant] = useState('');
  const [topK, setTopK] = useState('15');
  const [ensemble, setEnsemble] = useState<ExplanationSet | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [enCours, setEnCours] = useState(false);

  const charger = async (calculer: boolean) => {
    const id = Number(identifiant);
    if (!Number.isInteger(id) || id <= 0) {
      setErreur('Veuillez saisir un identifiant de prédiction valide.');
      setEnsemble(null);
      return;
    }
    setErreur(null);
    setEnCours(true);
    try {
      const reponse = calculer
        ? await api.generateExplanations(id, Number(topK))
        : await api.getExplanations(id);
      setEnsemble(reponse);
    } catch (error: unknown) {
      setEnsemble(null);
      setErreur(messageErreur(error));
    } finally {
      setEnCours(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Choisir une prédiction</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {erreur && <Alert variant="error">{erreur}</Alert>}
          <div className="grid gap-3 sm:grid-cols-3">
            <Input
              label="Identifiant de la prédiction"
              name="prediction_id"
              type="number"
              min="1"
              value={identifiant}
              placeholder="Ex. : 42"
              onChange={(event) => setIdentifiant(event.target.value)}
            />
            <Select
              label="Nombre de contributions"
              name="top_k"
              options={[
                { value: '5', label: '5' },
                { value: '10', label: '10' },
                { value: '15', label: '15' },
                { value: '25', label: '25' },
                { value: '50', label: '50' },
              ]}
              value={topK}
              onChange={(event) => setTopK(event.target.value)}
            />
          </div>
          <div className="flex gap-2">
            <Button variant="outline" loading={enCours} onClick={() => charger(false)}>
              Consulter les explications enregistrées
            </Button>
            <Button loading={enCours} onClick={() => charger(true)}>
              Calculer les explications
            </Button>
          </div>
        </CardContent>
      </Card>

      {ensemble && <AffichageExplications ensemble={ensemble} />}
    </div>
  );
}

function AffichageExplications({ ensemble }: { ensemble: ExplanationSet }) {
  const aucune =
    ensemble.ml_explanations.length === 0 &&
    ensemble.dl_explanations.length === 0 &&
    ensemble.fusion_explanations.length === 0;

  return (
    <div className="space-y-6">
      <Alert variant="info">{ensemble.disclaimer}</Alert>

      {ensemble.notes.length > 0 && (
        <Alert variant="warning" title="Notes">
          <ul className="list-disc pl-5">
            {ensemble.notes.map((note, index) => (
              <li key={index}>{note}</li>
            ))}
          </ul>
        </Alert>
      )}

      {aucune && (
        <EmptyState
          titre="Aucune explication disponible"
          description="Utilisez « Calculer les explications » pour générer les contributions."
        />
      )}

      {!aucune && (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card>
            <CardHeader>
              <CardTitle>Contributions ML (SHAP)</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <TableauContributions
                explications={ensemble.ml_explanations}
                valeurBase={ensemble.ml_base_value}
              />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Attributions DL (tokens)</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <TableauContributions explications={ensemble.dl_explanations} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Contributions de la fusion</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <TableauContributions explications={ensemble.fusion_explanations} />
            </CardContent>
          </Card>
        </div>
      )}

      {ensemble.fusion_summary && (
        <Card>
          <CardHeader>
            <CardTitle>Synthèse de la fusion</CardTitle>
          </CardHeader>
          <CardContent>
            <SynthèseFusion summary={ensemble.fusion_summary} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function TableauContributions({
  explications,
  valeurBase,
}: {
  explications: Explanation[];
  valeurBase?: number | null;
}) {
  if (explications.length === 0) {
    return (
      <div className="p-5">
        <EmptyState titre="Aucune contribution" />
      </div>
    );
  }
  return (
    <div className="max-h-96 overflow-auto">
      {valeurBase !== undefined && valeurBase !== null && (
        <p className="border-b border-slate-100 px-4 py-2 text-xs text-slate-500">
          Valeur de base : {formatNombre(valeurBase, 4)}
        </p>
      )}
      <Table>
        <TableHead>
          <TableRow>
            <TableHeaderCell>Variable / token</TableHeaderCell>
            <TableHeaderCell>Valeur</TableHeaderCell>
            <TableHeaderCell>Contribution</TableHeaderCell>
            <TableHeaderCell>Sens</TableHeaderCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {explications.map((item) => {
            const details = item.explanation_details ?? {};
            const direction = typeof details.direction === 'string' ? details.direction : null;
            return (
              <TableRow key={item.id}>
                <TableCell className="text-slate-800">{item.feature_name}</TableCell>
                <TableCell>{formatTexte(item.feature_value)}</TableCell>
                <TableCell>{formatNombre(item.feature_contribution, 4)}</TableCell>
                <TableCell>
                  {direction
                    ? (DIRECTION_LABELS[direction] ?? direction)
                    : NON_DISPONIBLE}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}

function SynthèseFusion({ summary }: { summary: Record<string, unknown> }) {
  const entrees: Array<[string, string]> = [];
  const ajouter = (cle: string, libelle: string) => {
    const valeur = summary[cle];
    if (typeof valeur === 'number') entrees.push([libelle, formatNombre(valeur, 4)]);
    else if (typeof valeur === 'string') entrees.push([libelle, valeur]);
  };
  ajouter('strategy', 'Stratégie');
  ajouter('strategy_used', 'Stratégie utilisée');
  ajouter('alpha', 'Alpha');
  ajouter('beta', 'Beta');
  ajouter('ml_probability', 'Probabilité ML');
  ajouter('dl_probability', 'Probabilité DL');
  ajouter('fusion_probability', 'Probabilité de fusion');
  ajouter('ml_contribution', 'Contribution ML');
  ajouter('dl_contribution', 'Contribution DL');

  if (entrees.length === 0) {
    return <EmptyState titre="Aucune synthèse disponible" />;
  }
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      {entrees.map(([libelle, valeur]) => (
        <InfoLigne key={libelle} label={libelle} valeur={valeur} />
      ))}
    </dl>
  );
}
