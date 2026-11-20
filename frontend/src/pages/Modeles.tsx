import { useMemo, useState, type FormEvent } from 'react';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { useJobPolling } from '../hooks/useJobPolling';
import { Alert } from '../components/ui/Alert';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { EmptyState } from '../components/ui/EmptyState';
import { Input } from '../components/ui/Input';
import { ProgressBar } from '../components/ui/ProgressBar';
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
import {
  JOB_STATUS_LABELS,
  JOB_TYPE_LABELS,
  ML_ALGORITHM_LABELS,
  MODEL_STATUS_LABELS,
  MODEL_TYPE_LABELS,
  label,
} from '../lib/labels';
import {
  formatDateHeure,
  formatEntier,
  formatPourcentage,
  formatTexte,
} from '../lib/format';
import type { ModelRecord, ModelType } from '../types';

const OPTIONS_TYPE_FILTRE = [
  { value: 'ML', label: 'Machine Learning' },
  { value: 'DL', label: 'Deep Learning' },
  { value: 'FUSION', label: 'Fusion ML + DL' },
];

/** Registre des modèles : entraînement, suivi des tâches, activation et suppression. */
export function Modeles() {
  const [onglet, setOnglet] = useState('modeles');
  const [filtreType, setFiltreType] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const modelesAsync = useAsync(
    () => api.listModels({ page, page_size: pageSize, model_type: filtreType || undefined }),
    [page, filtreType],
  );
  const tachesAsync = useAsync(() => api.listJobs(50), []);
  const tousModelesAsync = useAsync(() => api.listModels({ page: 1, page_size: 200 }), []);

  const jobPolling = useJobPolling((jobId) => api.getJob(jobId));
  const [erreurAction, setErreurAction] = useState<string | null>(null);

  const rechargerTout = () => {
    modelesAsync.recharger();
    tachesAsync.recharger();
    tousModelesAsync.recharger();
  };

  const activer = async (modele: ModelRecord) => {
    setErreurAction(null);
    try {
      await api.activateModel(modele.id);
      rechargerTout();
    } catch (error: unknown) {
      setErreurAction(messageErreur(error));
    }
  };

  const supprimer = async (modele: ModelRecord) => {
    if (!window.confirm(`Supprimer le modèle « ${modele.name} » ? Cette action est définitive.`)) {
      return;
    }
    setErreurAction(null);
    try {
      await api.deleteModel(modele.id);
      rechargerTout();
    } catch (error: unknown) {
      setErreurAction(messageErreur(error));
    }
  };

  const meta = modelesAsync.donnees?.meta;
  const total = meta?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      {erreurAction && <Alert variant="error">{erreurAction}</Alert>}

      <Tabs
        items={[
          { key: 'modeles', label: 'Modèles' },
          { key: 'entrainement', label: 'Entraînement' },
          { key: 'taches', label: 'Tâches' },
        ]}
        value={onglet}
        onChange={setOnglet}
      />

      {onglet === 'modeles' && (
        <Card>
          <CardHeader>
            <CardTitle>Modèles enregistrés</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="max-w-xs">
              <Select
                label="Filtrer par type"
                name="filtreType"
                placeholder="Tous les types"
                options={OPTIONS_TYPE_FILTRE}
                value={filtreType}
                onChange={(event) => {
                  setFiltreType(event.target.value);
                  setPage(1);
                }}
              />
            </div>

            {modelesAsync.chargement && <Chargement />}
            {modelesAsync.erreur && <Alert variant="error">{modelesAsync.erreur}</Alert>}
            {!modelesAsync.chargement &&
              !modelesAsync.erreur &&
              modelesAsync.donnees?.items.length === 0 && (
                <EmptyState
                  titre="Aucun modèle entraîné"
                  description="Rendez-vous dans l'onglet « Entraînement » pour créer un modèle."
                />
              )}

            {modelesAsync.donnees && modelesAsync.donnees.items.length > 0 && (
              <>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableHeaderCell>Nom</TableHeaderCell>
                      <TableHeaderCell>Type</TableHeaderCell>
                      <TableHeaderCell>Algorithme</TableHeaderCell>
                      <TableHeaderCell>Statut</TableHeaderCell>
                      <TableHeaderCell>F1</TableHeaderCell>
                      <TableHeaderCell>Créé le</TableHeaderCell>
                      <TableHeaderCell>Actions</TableHeaderCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {modelesAsync.donnees.items.map((modele) => (
                      <TableRow key={modele.id}>
                        <TableCell className="font-medium text-slate-800">{modele.name}</TableCell>
                        <TableCell>{label(MODEL_TYPE_LABELS, modele.model_type)}</TableCell>
                        <TableCell>{label(ML_ALGORITHM_LABELS, modele.algorithm)}</TableCell>
                        <TableCell>
                          <Badge variant={modele.status === 'ACTIVE' ? 'success' : 'neutral'}>
                            {label(MODEL_STATUS_LABELS, modele.status)}
                          </Badge>
                        </TableCell>
                        <TableCell>{formatPourcentage(lireMetrique(modele, 'f1_score'), 4)}</TableCell>
                        <TableCell>{formatDateHeure(modele.created_at)}</TableCell>
                        <TableCell>
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={modele.status === 'ACTIVE'}
                              onClick={() => activer(modele)}
                            >
                              Activer
                            </Button>
                            <Button size="sm" variant="danger" onClick={() => supprimer(modele)}>
                              Supprimer
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>

                {totalPages > 1 && (
                  <div className="flex items-center justify-between border-t border-slate-100 px-1 py-3 text-sm text-slate-600">
                    <span>
                      {formatEntier(total)} modèle(s) — page {page} sur {totalPages}
                    </span>
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={page <= 1}
                        onClick={() => setPage((value) => value - 1)}
                      >
                        Précédent
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={page >= totalPages}
                        onClick={() => setPage((value) => value + 1)}
                      >
                        Suivant
                      </Button>
                    </div>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      )}

      {onglet === 'entrainement' && (
        <FormulaireEntrainement
          modeles={tousModelesAsync.donnees?.items ?? []}
          onLance={(jobId) => jobPolling.demarrer(jobId)}
          onRecharge={rechargerTout}
          job={jobPolling.job}
          enCours={jobPolling.enCours}
          erreurJob={jobPolling.erreur}
        />
      )}

      {onglet === 'taches' && (
        <Card>
          <CardHeader>
            <CardTitle>Tâches d'entraînement</CardTitle>
            <Button size="sm" variant="outline" onClick={() => tachesAsync.recharger()}>
              Actualiser
            </Button>
          </CardHeader>
          <CardContent className="p-0">
            {tachesAsync.chargement && <Chargement />}
            {tachesAsync.erreur && <Alert variant="error">{tachesAsync.erreur}</Alert>}
            {!tachesAsync.chargement && tachesAsync.donnees?.length === 0 && (
              <div className="p-5">
                <EmptyState titre="Aucune tâche" description="Aucun entraînement n'a été lancé." />
              </div>
            )}
            {tachesAsync.donnees && tachesAsync.donnees.length > 0 && (
              <Table>
                <TableHead>
                  <TableRow>
                    <TableHeaderCell>Type</TableHeaderCell>
                    <TableHeaderCell>Statut</TableHeaderCell>
                    <TableHeaderCell>Progression</TableHeaderCell>
                    <TableHeaderCell>Message</TableHeaderCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {tachesAsync.donnees.map((tache) => (
                    <TableRow key={tache.job_id}>
                      <TableCell>{label(JOB_TYPE_LABELS, tache.job_type)}</TableCell>
                      <TableCell>
                        <Badge
                          variant={
                            tache.status === 'SUCCEEDED'
                              ? 'success'
                              : tache.status === 'FAILED'
                                ? 'danger'
                                : 'info'
                          }
                        >
                          {label(JOB_STATUS_LABELS, tache.status)}
                        </Badge>
                      </TableCell>
                      <TableCell className="w-48">
                        <ProgressBar value={tache.progress} />
                      </TableCell>
                      <TableCell>{formatTexte(tache.message ?? tache.error)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

/** Lit une métrique numérique dans le dictionnaire `metrics` du modèle. */
function lireMetrique(modele: ModelRecord, cle: string): number | null {
  const metrics = modele.metrics;
  if (!metrics) return null;
  const valeur = metrics[cle];
  return typeof valeur === 'number' ? valeur : null;
}

// --------------------------------------------------------------------
// Formulaire d'entraînement (ML, DL, fusion)
// --------------------------------------------------------------------
function FormulaireEntrainement({
  modeles,
  onLance,
  onRecharge,
  job,
  enCours,
  erreurJob,
}: {
  modeles: ModelRecord[];
  onLance: (jobId: string) => void;
  onRecharge: () => void;
  job: ReturnType<typeof useJobPolling>['job'];
  enCours: boolean;
  erreurJob: string | null;
}) {
  const [type, setType] = useState<ModelType>('ML');
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  // Paramètres d'entraînement.
  const [algorithme, setAlgorithme] = useState('');
  const [testSize, setTestSize] = useState('0.2');
  const [validationSize, setValidationSize] = useState('0.1');
  const [randomState, setRandomState] = useState('42');
  const [trainAll, setTrainAll] = useState(false);

  // Paramètres de fusion.
  const [strategie, setStrategie] = useState('weighted');
  const [mlModelId, setMlModelId] = useState('');
  const [dlModelId, setDlModelId] = useState('');

  const modelesMl = useMemo(() => modeles.filter((m) => m.model_type === 'ML'), [modeles]);
  const modelesDl = useMemo(() => modeles.filter((m) => m.model_type === 'DL'), [modeles]);

  const optionsAlgorithme =
    type === 'DL'
      ? [
          { value: 'auto', label: 'Automatique' },
          { value: 'bilstm', label: 'BiLSTM' },
          { value: 'transformer', label: 'Transformer' },
        ]
      : [
          { value: 'logistic_regression', label: 'Régression logistique' },
          { value: 'random_forest', label: 'Forêt aléatoire (Random Forest)' },
          { value: 'xgboost', label: 'XGBoost' },
        ];

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setEnvoi(true);
    try {
      let reponse;
      if (type === 'FUSION') {
        reponse = await api.trainFusion({
          strategy: strategie,
          ml_model_id: mlModelId ? Number(mlModelId) : null,
          dl_model_id: dlModelId ? Number(dlModelId) : null,
          test_size: Number(testSize),
          random_state: Number(randomState),
        });
      } else {
        const payload = {
          algorithm: algorithme || undefined,
          test_size: Number(testSize),
          validation_size: Number(validationSize),
          random_state: Number(randomState),
          train_all_algorithms: type === 'ML' ? trainAll : false,
        };
        reponse = type === 'ML' ? await api.trainMl(payload) : await api.trainDl(payload);
      }
      onLance(reponse.job_id);
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Lancer un entraînement</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4">
            {(erreur || erreurJob) && (
              <Alert variant="error" title="Entraînement impossible">
                {erreur ?? erreurJob}
              </Alert>
            )}

            <Select
              label="Approche"
              name="approche"
              options={[
                { value: 'ML', label: 'Machine Learning' },
                { value: 'DL', label: 'Deep Learning' },
                { value: 'FUSION', label: 'Fusion ML + DL' },
              ]}
              value={type}
              onChange={(event) => setType(event.target.value as ModelType)}
            />

            {type !== 'FUSION' && (
              <Select
                label="Algorithme"
                name="algorithme"
                placeholder="Par défaut"
                options={optionsAlgorithme}
                value={algorithme}
                onChange={(event) => setAlgorithme(event.target.value)}
              />
            )}

            {type === 'FUSION' && (
              <>
                <Select
                  label="Stratégie de fusion"
                  name="strategie"
                  options={[
                    { value: 'weighted', label: 'Moyenne pondérée' },
                    { value: 'stacking', label: 'Empilement (stacking)' },
                  ]}
                  value={strategie}
                  onChange={(event) => setStrategie(event.target.value)}
                />
                <Select
                  label="Modèle ML (facultatif)"
                  name="ml_model_id"
                  placeholder="Modèle actif par défaut"
                  options={modelesMl.map((m) => ({
                    value: String(m.id),
                    label: `${m.name} (${label(ML_ALGORITHM_LABELS, m.algorithm)})`,
                  }))}
                  value={mlModelId}
                  onChange={(event) => setMlModelId(event.target.value)}
                />
                <Select
                  label="Modèle DL (facultatif)"
                  name="dl_model_id"
                  placeholder="Modèle actif par défaut"
                  options={modelesDl.map((m) => ({
                    value: String(m.id),
                    label: `${m.name} (${label(ML_ALGORITHM_LABELS, m.algorithm)})`,
                  }))}
                  value={dlModelId}
                  onChange={(event) => setDlModelId(event.target.value)}
                />
              </>
            )}

            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Taille du test"
                name="test_size"
                type="number"
                step="0.05"
                min="0.06"
                max="0.49"
                value={testSize}
                onChange={(event) => setTestSize(event.target.value)}
              />
              {type !== 'FUSION' && (
                <Input
                  label="Taille de validation"
                  name="validation_size"
                  type="number"
                  step="0.05"
                  min="0"
                  max="0.39"
                  value={validationSize}
                  onChange={(event) => setValidationSize(event.target.value)}
                />
              )}
              <Input
                label="Graine aléatoire"
                name="random_state"
                type="number"
                value={randomState}
                onChange={(event) => setRandomState(event.target.value)}
              />
            </div>

            {type === 'ML' && (
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="checkbox"
                  checked={trainAll}
                  onChange={(event) => setTrainAll(event.target.checked)}
                  className="h-4 w-4 rounded border-slate-300"
                />
                Entraîner et comparer les trois algorithmes
              </label>
            )}

            <Button type="submit" loading={envoi} disabled={envoi || enCours}>
              Démarrer l'entraînement
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Progression de la tâche</CardTitle>
        </CardHeader>
        <CardContent>
          {!job ? (
            <EmptyState
              titre="Aucune tâche en cours"
              description="Lancez un entraînement pour suivre sa progression."
            />
          ) : (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-slate-700">
                  {label(JOB_TYPE_LABELS, job.job_type)} — {job.job_id}
                </span>
                <Badge
                  variant={
                    job.status === 'SUCCEEDED'
                      ? 'success'
                      : job.status === 'FAILED'
                        ? 'danger'
                        : 'info'
                  }
                >
                  {label(JOB_STATUS_LABELS, job.status)}
                </Badge>
              </div>
              <ProgressBar value={job.progress} label={job.message ?? 'En cours'} />

              {job.status === 'SUCCEEDED' && (
                <>
                  <Alert variant="success" title="Entraînement terminé">
                    Le modèle est disponible dans l'onglet « Modèles ».
                  </Alert>
                  <Button size="sm" variant="outline" onClick={onRecharge}>
                    Actualiser les listes
                  </Button>
                </>
              )}
              {job.status === 'FAILED' && (
                <Alert variant="error" title="Tâche en échec">
                  {job.error ?? 'Erreur inconnue.'}
                </Alert>
              )}

              {job.result && Object.keys(job.result).length > 0 && (
                <ResultatJob resultat={job.result} />
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

/** Affiche quelques indicateurs clés du résultat brut d'une tâche. */
function ResultatJob({ resultat }: { resultat: Record<string, unknown> }) {
  const cles = ['algorithm', 'version', 'f1_score', 'accuracy', 'roc_auc'];
  const entrees = cles.filter((cle) => resultat[cle] !== undefined);
  if (entrees.length === 0) return null;
  return (
    <dl className="grid grid-cols-2 gap-2 rounded-md bg-slate-50 px-3 py-2 text-sm">
      {entrees.map((cle) => (
        <div key={cle}>
          <dt className="text-xs uppercase tracking-wide text-slate-400">{cle}</dt>
          <dd className="text-slate-700">{formatDureeOuTexte(resultat[cle])}</dd>
        </div>
      ))}
    </dl>
  );
}

function formatDureeOuTexte(valeur: unknown): string {
  if (typeof valeur === 'number') {
    return Number.isInteger(valeur) ? formatEntier(valeur) : formatPourcentage(valeur, 4);
  }
  return formatTexte(typeof valeur === 'string' ? valeur : null);
}
