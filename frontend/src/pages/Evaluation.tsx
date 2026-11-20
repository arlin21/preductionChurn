import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { Alert } from '../components/ui/Alert';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { EmptyState } from '../components/ui/EmptyState';
import { InfoLigne } from '../components/ui/InfoLigne';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from '../components/ui/Table';
import { APPROACH_LABELS, ML_ALGORITHM_LABELS, label } from '../lib/labels';
import {
  formatDuree,
  formatEntier,
  formatMemoire,
  formatNombre,
  formatOctets,
  formatPourcentage,
  NON_DISPONIBLE,
} from '../lib/format';
import type { ComparisonRow, CostComparisonResponse, EvaluationResponse } from '../types';

type MetriqueComparaison =
  | 'accuracy'
  | 'precision'
  | 'recall'
  | 'f1_score'
  | 'roc_auc'
  | 'pr_auc';

const METRIQUES: Array<{ cle: MetriqueComparaison; label: string }> = [
  { cle: 'accuracy', label: 'Exactitude' },
  { cle: 'precision', label: 'Précision' },
  { cle: 'recall', label: 'Rappel' },
  { cle: 'f1_score', label: 'F1' },
  { cle: 'roc_auc', label: 'ROC-AUC' },
  { cle: 'pr_auc', label: 'PR-AUC' },
];

const APPROCHES = ['ML', 'DL', 'FUSION'] as const;

/** Évaluation comparative des approches (métriques et coûts). */
export function Evaluation() {
  const comparaisonAsync = useAsync(() => api.evaluationComparison({}), []);
  const coutsAsync = useAsync(() => api.evaluationCosts(), []);

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Comparaison des approches</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {comparaisonAsync.chargement && <Chargement />}
          {comparaisonAsync.erreur && (
            <Alert variant="error" title="Calcul impossible">
              {comparaisonAsync.erreur}
            </Alert>
          )}
          {comparaisonAsync.donnees && <Comparaison rapport={comparaisonAsync.donnees} />}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Coûts comparés</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {coutsAsync.chargement && <Chargement />}
          {coutsAsync.erreur && (
            <Alert variant="error" title="Calcul impossible">
              {coutsAsync.erreur}
            </Alert>
          )}
          {coutsAsync.donnees && <Couts rapport={coutsAsync.donnees} />}
        </CardContent>
      </Card>
    </div>
  );
}

function Comparaison({ rapport }: { rapport: EvaluationResponse }) {
  const { comparison, recommended_approach, recommendation_reason, limitations, same_test_population, common_test_size } =
    rapport;

  if (comparison.length === 0) {
    return (
      <div className="space-y-4">
        <EmptyState
          titre="Aucune comparaison disponible"
          description="Entraînez les modèles ML et DL, puis relancez la comparaison."
        />
        {limitations.length > 0 && (
          <Alert variant="warning" title="Limitations">
            <ul className="list-disc pl-5">
              {limitations.map((limite, index) => (
                <li key={index}>{limite}</li>
              ))}
            </ul>
          </Alert>
        )}
      </div>
    );
  }

  const donneesMetriques = METRIQUES.map((metrique) => {
    const ligne: Record<string, number | string> = { metrique: metrique.label };
    for (const row of comparison) {
      const valeur = row[metrique.cle];
      if (valeur !== null) ligne[row.approach] = valeur;
    }
    return ligne;
  });

  return (
    <div className="space-y-6">
      {recommended_approach && (
        <Alert variant="success" title={`Approche recommandée : ${label(APPROACH_LABELS, recommended_approach)}`}>
          {recommendation_reason ?? ''}
        </Alert>
      )}

      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <InfoLigne
          label="Population de test commune"
          valeur={formatEntier(common_test_size)}
        />
        <InfoLigne
          label="Population identique"
          valeur={same_test_population ? 'Oui' : 'Non'}
        />
      </dl>

      <div>
        <p className="mb-2 text-sm font-medium text-slate-700">Métriques par approche</p>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={donneesMetriques} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="metrique" tick={{ fontSize: 12 }} />
              <YAxis domain={[0, 1]} tick={{ fontSize: 12 }} />
              <Tooltip
                formatter={(value: unknown): string => formatPourcentage(Number(value), 2)}
              />
              <Legend />
              <Bar dataKey="ML" name="Machine Learning" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              <Bar dataKey="DL" name="Deep Learning" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              <Bar dataKey="FUSION" name="Fusion ML + DL" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <TableauComparaison lignes={comparison} />

      {limitations.length > 0 && (
        <Alert variant="warning" title="Limitations">
          <ul className="list-disc pl-5">
            {limitations.map((limite, index) => (
              <li key={index}>{limite}</li>
            ))}
          </ul>
        </Alert>
      )}
    </div>
  );
}

function TableauComparaison({ lignes }: { lignes: ComparisonRow[] }) {
  return (
    <Table>
      <TableHead>
        <TableRow>
          <TableHeaderCell>Approche</TableHeaderCell>
          <TableHeaderCell>Algorithme</TableHeaderCell>
          <TableHeaderCell>Échantillon</TableHeaderCell>
          <TableHeaderCell>Exactitude</TableHeaderCell>
          <TableHeaderCell>Précision</TableHeaderCell>
          <TableHeaderCell>Rappel</TableHeaderCell>
          <TableHeaderCell>F1</TableHeaderCell>
          <TableHeaderCell>ROC-AUC</TableHeaderCell>
          <TableHeaderCell>PR-AUC</TableHeaderCell>
          <TableHeaderCell>Entraînement</TableHeaderCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {lignes.map((row) => (
          <TableRow key={row.approach}>
            <TableCell className="font-medium text-slate-800">
              {label(APPROACH_LABELS, row.approach)}
            </TableCell>
            <TableCell>{row.algorithm ? label(ML_ALGORITHM_LABELS, row.algorithm) : NON_DISPONIBLE}</TableCell>
            <TableCell>{formatEntier(row.sample_size)}</TableCell>
            <TableCell>{formatPourcentage(row.accuracy, 4)}</TableCell>
            <TableCell>{formatPourcentage(row.precision, 4)}</TableCell>
            <TableCell>{formatPourcentage(row.recall, 4)}</TableCell>
            <TableCell>{formatPourcentage(row.f1_score, 4)}</TableCell>
            <TableCell>{formatPourcentage(row.roc_auc, 4)}</TableCell>
            <TableCell>{formatPourcentage(row.pr_auc, 4)}</TableCell>
            <TableCell>{formatDuree(row.training_time)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function Couts({ rapport }: { rapport: CostComparisonResponse }) {
  const { rows, summary } = rapport;

  if (rows.length === 0) {
    return (
      <EmptyState
        titre="Aucun coût disponible"
        description="Entraînez au moins un modèle pour comparer les coûts."
      />
    );
  }

  const donneesCout = APPROCHES.map((approche) => {
    const synthèse = summary?.[approche];
    return {
      approche: label(APPROACH_LABELS, approche),
      entraînement: synthèse?.mean_training_time ?? null,
      inférence: synthèse?.mean_inference_time ?? null,
      mémoire: synthèse?.mean_memory_usage ?? null,
    };
  });

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <div>
          <p className="mb-2 text-sm font-medium text-slate-700">
            Temps moyens (secondes)
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={donneesCout} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="approche" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(value: unknown): string => `${formatNombre(Number(value), 2)} s`} />
                <Legend />
                <Bar dataKey="entraînement" name="Entraînement" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="inférence" name="Inférence" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div>
          <p className="mb-2 text-sm font-medium text-slate-700">Mémoire moyenne (Mo)</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={donneesCout} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="approche" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(value: unknown): string => formatMemoire(Number(value))} />
                <Bar dataKey="mémoire" name="Mémoire" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <Table>
        <TableHead>
          <TableRow>
            <TableHeaderCell>Approche</TableHeaderCell>
            <TableHeaderCell>Modèle n°</TableHeaderCell>
            <TableHeaderCell>Algorithme</TableHeaderCell>
            <TableHeaderCell>Entraînement</TableHeaderCell>
            <TableHeaderCell>Inférence</TableHeaderCell>
            <TableHeaderCell>Inférence / 1 000</TableHeaderCell>
            <TableHeaderCell>Mémoire</TableHeaderCell>
            <TableHeaderCell>Taille</TableHeaderCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((row, index) => (
            <TableRow key={`${row.approach}-${row.model_id ?? index}`}>
              <TableCell className="font-medium text-slate-800">
                {label(APPROACH_LABELS, row.approach)}
              </TableCell>
              <TableCell>{formatEntier(row.model_id ?? null)}</TableCell>
              <TableCell>{row.algorithm ? label(ML_ALGORITHM_LABELS, row.algorithm) : NON_DISPONIBLE}</TableCell>
              <TableCell>{formatDuree(row.training_time)}</TableCell>
              <TableCell>{formatDuree(row.inference_time ?? null)}</TableCell>
              <TableCell>
                {row.inference_time_per_1000 === null
                  ? NON_DISPONIBLE
                  : `${formatNombre(row.inference_time_per_1000, 4)} s`}
              </TableCell>
              <TableCell>{formatMemoire(row.memory_usage)}</TableCell>
              <TableCell>{formatOctets(row.model_size_bytes)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      {!summary && (
        <Alert variant="info">Aucune synthèse agrégée n'est disponible pour ces coûts.</Alert>
      )}
    </div>
  );
}
