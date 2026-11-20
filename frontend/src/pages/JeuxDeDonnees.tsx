import { useRef, useState, type FormEvent } from 'react';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { useJobPolling } from '../hooks/useJobPolling';
import { Alert } from '../components/ui/Alert';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { Dialog } from '../components/ui/Dialog';
import { EmptyState } from '../components/ui/EmptyState';
import { Input } from '../components/ui/Input';
import { Pagination } from '../components/ui/Pagination';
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
  DATASET_STATUS_LABELS,
  DATASET_TYPE_LABELS,
  JOB_STATUS_LABELS,
  label,
} from '../lib/labels';
import { formatDateHeure, formatEntier, formatOctets } from '../lib/format';
import type { Dataset, DatasetValidationReport, ImportResult } from '../types';

const OPTIONS_TYPE = [
  { value: 'TABULAR', label: 'Données structurées' },
  { value: 'TEXT', label: 'Données textuelles' },
];

const OPTIONS_STATUT = [
  { value: 'IMPORTED', label: 'Importé' },
  { value: 'VALIDATED', label: 'Validé' },
  { value: 'PREPROCESSED', label: 'Prétraité' },
  { value: 'REJECTED', label: 'Rejeté' },
];

/** Gestion des jeux de données : import CSV, aperçu, validation et prétraitement. */
export function JeuxDeDonnees() {
  const [onglet, setOnglet] = useState('liste');
  const [page, setPage] = useState(1);
  const [filtreType, setFiltreType] = useState('');
  const [filtreStatut, setFiltreStatut] = useState('');

  const donneesAsync = useAsync(
    () =>
      api.listDatasets({
        page,
        page_size: 20,
        dataset_type: filtreType || undefined,
        status: filtreStatut || undefined,
      }),
    [page, filtreType, filtreStatut],
  );

  const templatesAsync = useAsync(() => api.datasetTemplates(), []);

  const preprocessJob = useJobPolling((jobId) => api.preprocessStatus(jobId));
  const [preprocessErreur, setPreprocessErreur] = useState<string | null>(null);

  // Aperçu d'un jeu de données.
  const [apercuOuvert, setApercuOuvert] = useState(false);
  const [apercuLignes, setApercuLignes] = useState<Array<Record<string, unknown>>>([]);
  const [apercuChargement, setApercuChargement] = useState(false);
  const [apercuErreur, setApercuErreur] = useState<string | null>(null);
  const [apercuTitre, setApercuTitre] = useState('');

  // Rapport de validation.
  const [rapport, setRapport] = useState<DatasetValidationReport | null>(null);

  const lancerApercu = async (dataset: Dataset) => {
    setApercuTitre(`Aperçu — ${dataset.name}`);
    setApercuOuvert(true);
    setApercuChargement(true);
    setApercuErreur(null);
    setApercuLignes([]);
    try {
      const lignes = await api.previewDataset(dataset.id, 20);
      setApercuLignes(lignes);
    } catch (error: unknown) {
      setApercuErreur(messageErreur(error));
    } finally {
      setApercuChargement(false);
    }
  };

  const lancerValidation = async (dataset: Dataset) => {
    try {
      const resultat = await api.validateDataset(dataset.id);
      setRapport(resultat);
      donneesAsync.recharger();
    } catch (error: unknown) {
      setRapport(null);
      setPreprocessErreur(messageErreur(error));
    }
  };

  const lancerPretraitement = async () => {
    setPreprocessErreur(null);
    try {
      const job = await api.preprocess();
      preprocessJob.demarrer(job.job_id);
    } catch (error: unknown) {
      setPreprocessErreur(messageErreur(error));
    }
  };

  const meta = donneesAsync.donnees?.meta;

  return (
    <div className="space-y-6">
      <Tabs
        items={[
          { key: 'liste', label: 'Jeux de données' },
          { key: 'import', label: 'Importer un CSV' },
          { key: 'pretraitement', label: 'Préparation des données' },
        ]}
        value={onglet}
        onChange={setOnglet}
      />

      {onglet === 'liste' && (
        <Card>
          <CardHeader>
            <CardTitle>Jeux de données importés</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              <Select
                label="Type"
                name="filtreType"
                placeholder="Tous les types"
                options={OPTIONS_TYPE}
                value={filtreType}
                onChange={(event) => {
                  setFiltreType(event.target.value);
                  setPage(1);
                }}
              />
              <Select
                label="Statut"
                name="filtreStatut"
                placeholder="Tous les statuts"
                options={OPTIONS_STATUT}
                value={filtreStatut}
                onChange={(event) => {
                  setFiltreStatut(event.target.value);
                  setPage(1);
                }}
              />
            </div>

            {donneesAsync.chargement && <Chargement />}
            {donneesAsync.erreur && (
              <Alert variant="error" title="Chargement impossible">
                {donneesAsync.erreur}
              </Alert>
            )}
            {!donneesAsync.chargement &&
              !donneesAsync.erreur &&
              donneesAsync.donnees &&
              donneesAsync.donnees.items.length === 0 && (
                <EmptyState
                  titre="Aucun jeu de données"
                  description="Importez un fichier CSV pour commencer."
                />
              )}

            {donneesAsync.donnees && donneesAsync.donnees.items.length > 0 && (
              <>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableHeaderCell>Nom</TableHeaderCell>
                      <TableHeaderCell>Type</TableHeaderCell>
                      <TableHeaderCell>Statut</TableHeaderCell>
                      <TableHeaderCell>Lignes</TableHeaderCell>
                      <TableHeaderCell>Taille</TableHeaderCell>
                      <TableHeaderCell>Importé le</TableHeaderCell>
                      <TableHeaderCell>Actions</TableHeaderCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {donneesAsync.donnees.items.map((dataset) => (
                      <TableRow key={dataset.id}>
                        <TableCell className="font-medium text-slate-800">
                          {dataset.name}
                          {dataset.description && (
                            <span className="block text-xs text-slate-400">
                              {dataset.description}
                            </span>
                          )}
                        </TableCell>
                        <TableCell>
                          {label(DATASET_TYPE_LABELS, dataset.dataset_type)}
                        </TableCell>
                        <TableCell>
                          <Badge variant="neutral">
                            {label(DATASET_STATUS_LABELS, dataset.status)}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          {formatEntier(dataset.valid_records)} / {formatEntier(dataset.total_records)}
                        </TableCell>
                        <TableCell>{formatOctets(dataset.file_size_bytes)}</TableCell>
                        <TableCell>{formatDateHeure(dataset.created_at)}</TableCell>
                        <TableCell>
                          <div className="flex gap-2">
                            <Button size="sm" variant="outline" onClick={() => lancerApercu(dataset)}>
                              Aperçu
                            </Button>
                            <Button size="sm" variant="outline" onClick={() => lancerValidation(dataset)}>
                              Valider
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                {meta && <Pagination meta={meta} onChange={setPage} />}
              </>
            )}
          </CardContent>
        </Card>
      )}

      {onglet === 'import' && (
        <FormulaireImport
          templates={templatesAsync.donnees ?? []}
          templatesChargement={templatesAsync.chargement}
          onImporte={() => donneesAsync.recharger()}
        />
      )}

      {onglet === 'pretraitement' && (
        <Card>
          <CardHeader>
            <CardTitle>Préparation des données</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-600">
              Lance l'analyse et le nettoyage des données importées (tâche longue exécutée en
              arrière-plan). La progression est mise à jour automatiquement.
            </p>

            {preprocessErreur && <Alert variant="error">{preprocessErreur}</Alert>}
            {preprocessJob.erreur && <Alert variant="error">{preprocessJob.erreur}</Alert>}

            <Button
              onClick={lancerPretraitement}
              loading={preprocessJob.enCours}
              disabled={preprocessJob.enCours}
            >
              Lancer la préparation
            </Button>

            {preprocessJob.job && (
              <div className="space-y-2 rounded-md border border-slate-200 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-slate-700">
                    Tâche {preprocessJob.job.job_id}
                  </span>
                  <Badge
                    variant={
                      preprocessJob.job.status === 'SUCCEEDED'
                        ? 'success'
                        : preprocessJob.job.status === 'FAILED'
                          ? 'danger'
                          : 'info'
                    }
                  >
                    {label(JOB_STATUS_LABELS, preprocessJob.job.status)}
                  </Badge>
                </div>
                <ProgressBar
                  value={preprocessJob.job.progress}
                  label={preprocessJob.job.message ?? 'En cours'}
                />
                {preprocessJob.job.error && (
                  <Alert variant="error" title="Échec de la tâche">
                    {preprocessJob.job.error}
                  </Alert>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Aperçu */}
      <Dialog
        open={apercuOuvert}
        onClose={() => setApercuOuvert(false)}
        title={apercuTitre}
      >
        {apercuChargement && <Chargement hauteur="h-32" />}
        {apercuErreur && <Alert variant="error">{apercuErreur}</Alert>}
        {!apercuChargement && !apercuErreur && apercuLignes.length === 0 && (
          <EmptyState titre="Aucune ligne à afficher" />
        )}
        {!apercuChargement && apercuLignes.length > 0 && (
          <ApercuTableau lignes={apercuLignes} />
        )}
      </Dialog>

      {/* Rapport de validation */}
      <Dialog
        open={rapport !== null}
        onClose={() => setRapport(null)}
        title="Rapport de validation"
      >
        {rapport && <RapportValidation rapport={rapport} />}
      </Dialog>
    </div>
  );
}

// --------------------------------------------------------------------
// Formulaire d'import
// --------------------------------------------------------------------
function FormulaireImport({
  templates,
  templatesChargement,
  onImporte,
}: {
  templates: Array<{ name: string; filename: string; dataset_type: string; size_bytes: number }>;
  templatesChargement: boolean;
  onImporte: () => void;
}) {
  const fichierRef = useRef<HTMLInputElement>(null);
  const [type, setType] = useState('TABULAR');
  const [nom, setNom] = useState('');
  const [description, setDescription] = useState('');
  const [enCours, setEnCours] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [resultat, setResultat] = useState<ImportResult | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setResultat(null);
    const fichier = fichierRef.current?.files?.[0];
    if (!fichier) {
      setErreur('Veuillez sélectionner un fichier CSV.');
      return;
    }
    const formData = new FormData();
    formData.append('file', fichier);
    formData.append('dataset_type', type);
    if (nom.trim()) formData.append('name', nom.trim());
    if (description.trim()) formData.append('description', description.trim());

    setEnCours(true);
    try {
      const reponse = await api.importDataset(formData);
      setResultat(reponse);
      setNom('');
      setDescription('');
      if (fichierRef.current) fichierRef.current.value = '';
      onImporte();
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setEnCours(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Importer un fichier CSV</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4">
            {erreur && <Alert variant="error" title="Import impossible">{erreur}</Alert>}

            <div className="flex flex-col gap-1">
              <label htmlFor="fichier-csv" className="text-sm font-medium text-slate-700">
                Fichier CSV (UTF-8 ou Latin-1)
              </label>
              <input
                id="fichier-csv"
                ref={fichierRef}
                type="file"
                accept=".csv"
                className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm file:mr-3 file:rounded file:border-0 file:bg-slate-100 file:px-3 file:py-1.5 file:text-slate-700"
              />
            </div>

            <Select
              label="Type de jeu de données"
              name="dataset_type"
              options={OPTIONS_TYPE}
              value={type}
              onChange={(event) => setType(event.target.value)}
            />
            <Input
              label="Nom (facultatif)"
              name="name"
              value={nom}
              onChange={(event) => setNom(event.target.value)}
              placeholder="Ex. : Clients de janvier"
            />
            <Input
              label="Description (facultatif)"
              name="description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />

            <Button type="submit" loading={enCours}>
              Importer
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Gabarits CSV disponibles</CardTitle>
        </CardHeader>
        <CardContent>
          {templatesChargement && <Chargement hauteur="h-24" />}
          {!templatesChargement && templates.length === 0 && (
            <EmptyState titre="Aucun gabarit disponible" />
          )}
          {templates.length > 0 && (
            <ul className="space-y-2 text-sm">
              {templates.map((template) => (
                <li
                  key={template.filename}
                  className="flex items-center justify-between rounded-md border border-slate-200 px-3 py-2"
                >
                  <span>
                    <span className="font-medium text-slate-800">{template.name}</span>
                    <span className="block text-xs text-slate-400">{template.filename}</span>
                  </span>
                  <Badge variant="brand">
                    {label(DATASET_TYPE_LABELS, template.dataset_type)}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {resultat && (
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Résultat de l'import</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid grid-cols-3 gap-3 text-sm">
              <Info label="Lignes lues" valeur={formatEntier(resultat.total_rows)} />
              <Info label="Lignes acceptées" valeur={formatEntier(resultat.accepted_rows)} />
              <Info label="Lignes rejetées" valeur={formatEntier(resultat.rejected_rows)} />
            </div>
            {resultat.missing_columns.length > 0 && (
              <Alert variant="warning" title="Colonnes manquantes">
                {resultat.missing_columns.join(', ')}
              </Alert>
            )}
            {resultat.errors.length > 0 && (
              <Alert variant="error" title="Erreurs">
                <ul className="list-disc pl-5">
                  {resultat.errors.map((message, index) => (
                    <li key={index}>{message}</li>
                  ))}
                </ul>
              </Alert>
            )}
            {resultat.warnings.length > 0 && (
              <Alert variant="warning" title="Avertissements">
                <ul className="list-disc pl-5">
                  {resultat.warnings.map((message, index) => (
                    <li key={index}>{message}</li>
                  ))}
                </ul>
              </Alert>
            )}
            {resultat.preview.length > 0 && (
              <ApercuTableau lignes={resultat.preview} />
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Info({ label: libelle, valeur }: { label: string; valeur: string }) {
  return (
    <div className="rounded-md bg-slate-50 px-3 py-2">
      <p className="text-xs uppercase tracking-wide text-slate-400">{libelle}</p>
      <p className="font-medium text-slate-800">{valeur}</p>
    </div>
  );
}

/** Affiche dynamiquement les colonnes renvoyées par l'API (aucune colonne inventée). */
function ApercuTableau({ lignes }: { lignes: Array<Record<string, unknown>> }) {
  const colonnes = Array.from(new Set(lignes.flatMap((ligne) => Object.keys(ligne))));
  if (colonnes.length === 0) return <EmptyState titre="Aucune colonne à afficher" />;
  return (
    <div className="max-h-96 overflow-auto">
      <Table>
        <TableHead>
          <TableRow>
            {colonnes.map((colonne) => (
              <TableHeaderCell key={colonne}>{colonne}</TableHeaderCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>
          {lignes.map((ligne, index) => (
            <TableRow key={index}>
              {colonnes.map((colonne) => (
                <TableCell key={colonne}>
                  {ligne[colonne] === null || ligne[colonne] === undefined
                    ? 'Non disponible'
                    : String(ligne[colonne])}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

function RapportValidation({ rapport }: { rapport: DatasetValidationReport }) {
  return (
    <div className="space-y-4 text-sm">
      <Alert variant={rapport.is_valid ? 'success' : 'warning'}>
        {rapport.is_valid
          ? 'Le jeu de données est valide.'
          : 'Le jeu de données présente des anomalies.'}
      </Alert>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Info label="Lignes totales" valeur={formatEntier(rapport.total_rows)} />
        <Info label="Lignes valides" valeur={formatEntier(rapport.valid_rows)} />
        <Info label="Lignes invalides" valeur={formatEntier(rapport.invalid_rows)} />
        <Info label="Identifiants en double" valeur={formatEntier(rapport.duplicate_customer_ids)} />
        <Info label="Clients connus" valeur={formatEntier(rapport.matched_customer_ids)} />
        <Info label="Clients inconnus" valeur={formatEntier(rapport.unknown_customer_ids)} />
      </div>
      {rapport.missing_columns.length > 0 && (
        <Alert variant="warning" title="Colonnes manquantes">
          {rapport.missing_columns.join(', ')}
        </Alert>
      )}
      {Object.keys(rapport.missing_values).length > 0 && (
        <div>
          <p className="mb-1 font-medium text-slate-700">Valeurs manquantes par colonne</p>
          <ul className="list-disc pl-5 text-slate-600">
            {Object.entries(rapport.missing_values).map(([colonne, nombre]) => (
              <li key={colonne}>
                {colonne} : {formatEntier(nombre)}
              </li>
            ))}
          </ul>
        </div>
      )}
      {rapport.errors.length > 0 && (
        <Alert variant="error" title="Erreurs">
          <ul className="list-disc pl-5">
            {rapport.errors.map((message, index) => (
              <li key={index}>{message}</li>
            ))}
          </ul>
        </Alert>
      )}
      {rapport.warnings.length > 0 && (
        <Alert variant="warning" title="Avertissements">
          <ul className="list-disc pl-5">
            {rapport.warnings.map((message, index) => (
              <li key={index}>{message}</li>
            ))}
          </ul>
        </Alert>
      )}
      <p className="text-xs text-slate-400">Jeu de données n° {formatEntier(rapport.dataset_id)}</p>
    </div>
  );
}
