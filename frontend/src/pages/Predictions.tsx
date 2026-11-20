import { useState, type FormEvent } from 'react';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { Alert } from '../components/ui/Alert';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { Dialog } from '../components/ui/Dialog';
import { EmptyState } from '../components/ui/EmptyState';
import { InfoLigne } from '../components/ui/InfoLigne';
import { Input } from '../components/ui/Input';
import { Pagination } from '../components/ui/Pagination';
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
  ML_ALGORITHM_LABELS,
  ORDER_BY_LABELS,
  RISK_LABELS,
  label,
  varianteRisque,
} from '../lib/labels';
import {
  formatBooleen,
  formatDateHeure,
  formatEntier,
  formatNombre,
  formatPourcentage,
  formatTexte,
  NON_DISPONIBLE,
} from '../lib/format';
import type {
  Approach,
  ModelRecord,
  OrderBy,
  Prediction,
  PredictionDetail,
  PredictionRunResult,
} from '../types';

const OPTIONS_NIVEAU = [
  { value: 'LOW', label: 'Risque faible' },
  { value: 'MEDIUM', label: 'Risque moyen' },
  { value: 'HIGH', label: 'Risque élevé' },
];

const OPTIONS_TRI: { value: OrderBy; label: string }[] = [
  { value: 'fusion_desc', label: ORDER_BY_LABELS.fusion_desc },
  { value: 'fusion_asc', label: ORDER_BY_LABELS.fusion_asc },
  { value: 'ml_desc', label: ORDER_BY_LABELS.ml_desc },
  { value: 'dl_desc', label: ORDER_BY_LABELS.dl_desc },
  { value: 'recent', label: ORDER_BY_LABELS.recent },
];

/** Prédictions : lancement ML / DL / fusion et historique consultable. */
export function Predictions() {
  const [onglet, setOnglet] = useState('lancer');
  const [page, setPage] = useState(1);
  const [filtreNiveau, setFiltreNiveau] = useState('');
  const [recherche, setRecherche] = useState('');
  const [tri, setTri] = useState<OrderBy>('fusion_desc');

  const listeAsync = useAsync(
    () =>
      api.listPredictions({
        page,
        page_size: 20,
        risk_level: filtreNiveau || undefined,
        search: recherche.trim() || undefined,
        order_by: tri,
      }),
    [page, filtreNiveau, recherche, tri],
  );

  const [detail, setDetail] = useState<PredictionDetail | null>(null);
  const [detailErreur, setDetailErreur] = useState<string | null>(null);
  const [detailChargement, setDetailChargement] = useState(false);
  const [erreurAction, setErreurAction] = useState<string | null>(null);

  const ouvrirDetail = async (prediction: Prediction) => {
    setDetail(null);
    setDetailErreur(null);
    setDetailChargement(true);
    try {
      const reponse = await api.getPrediction(prediction.id);
      setDetail(reponse);
    } catch (error: unknown) {
      setDetailErreur(messageErreur(error));
    } finally {
      setDetailChargement(false);
    }
  };

  const supprimerTout = async () => {
    if (!window.confirm('Supprimer toutes les prédictions enregistrées ? Cette action est définitive.')) {
      return;
    }
    setErreurAction(null);
    try {
      await api.deletePredictions();
      listeAsync.recharger();
    } catch (error: unknown) {
      setErreurAction(messageErreur(error));
    }
  };

  return (
    <div className="space-y-6">
      {erreurAction && <Alert variant="error">{erreurAction}</Alert>}

      <Tabs
        items={[
          { key: 'lancer', label: 'Lancer une prédiction' },
          { key: 'historique', label: 'Historique' },
        ]}
        value={onglet}
        onChange={setOnglet}
      />

      {onglet === 'lancer' && <FormulairePrediction onTermine={() => listeAsync.recharger()} />}

      {onglet === 'historique' && (
        <Card>
          <CardHeader>
            <CardTitle>Prédictions enregistrées</CardTitle>
            <Button size="sm" variant="danger" onClick={supprimerTout}>
              Tout supprimer
            </Button>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              <Select
                label="Niveau de risque"
                name="filtreNiveau"
                placeholder="Tous les niveaux"
                options={OPTIONS_NIVEAU}
                value={filtreNiveau}
                onChange={(event) => {
                  setFiltreNiveau(event.target.value);
                  setPage(1);
                }}
              />
              <Input
                label="Recherche (identifiant client)"
                name="recherche"
                value={recherche}
                placeholder="Ex. : C-1001"
                onChange={(event) => {
                  setRecherche(event.target.value);
                  setPage(1);
                }}
              />
              <Select
                label="Trier par"
                name="tri"
                options={OPTIONS_TRI}
                value={tri}
                onChange={(event) => {
                  setTri(event.target.value as OrderBy);
                  setPage(1);
                }}
              />
            </div>

            {listeAsync.chargement && <Chargement />}
            {listeAsync.erreur && (
              <Alert variant="error" title="Chargement impossible">
                {listeAsync.erreur}
              </Alert>
            )}
            {!listeAsync.chargement &&
              !listeAsync.erreur &&
              listeAsync.donnees?.items.length === 0 && (
                <EmptyState
                  titre="Aucune prédiction"
                  description="Lancez une prédiction pour alimenter cet historique."
                />
              )}

            {listeAsync.donnees && listeAsync.donnees.items.length > 0 && (
              <>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableHeaderCell>Client</TableHeaderCell>
                      <TableHeaderCell>Score fusion</TableHeaderCell>
                      <TableHeaderCell>Score ML</TableHeaderCell>
                      <TableHeaderCell>Score DL</TableHeaderCell>
                      <TableHeaderCell>Niveau</TableHeaderCell>
                      <TableHeaderCell>Version</TableHeaderCell>
                      <TableHeaderCell>Date</TableHeaderCell>
                      <TableHeaderCell>Détail</TableHeaderCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {listeAsync.donnees.items.map((prediction) => (
                      <TableRow key={prediction.id}>
                        <TableCell className="font-medium text-slate-800">
                          {prediction.customer_id}
                        </TableCell>
                        <TableCell>{formatPourcentage(prediction.fusion_probability)}</TableCell>
                        <TableCell>{formatPourcentage(prediction.ml_probability)}</TableCell>
                        <TableCell>{formatPourcentage(prediction.dl_probability)}</TableCell>
                        <TableCell>
                          <Badge variant={varianteRisque(prediction.risk_level)}>
                            {label(RISK_LABELS, prediction.risk_level)}
                          </Badge>
                        </TableCell>
                        <TableCell>{formatTexte(prediction.model_version)}</TableCell>
                        <TableCell>{formatDateHeure(prediction.created_at)}</TableCell>
                        <TableCell>
                          <Button size="sm" variant="outline" onClick={() => ouvrirDetail(prediction)}>
                            Consulter
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                {listeAsync.donnees.meta && (
                  <Pagination meta={listeAsync.donnees.meta} onChange={setPage} />
                )}
              </>
            )}
          </CardContent>
        </Card>
      )}

      <Dialog
        open={detail !== null || detailChargement || detailErreur !== null}
        onClose={() => {
          setDetail(null);
          setDetailErreur(null);
        }}
        title={detail ? `Prédiction n° ${detail.id}` : 'Détail de la prédiction'}
      >
        {detailChargement && <Chargement hauteur="h-32" />}
        {detailErreur && <Alert variant="error">{detailErreur}</Alert>}
        {detail && <DetailPrediction detail={detail} />}
      </Dialog>
    </div>
  );
}

function DetailPrediction({ detail }: { detail: PredictionDetail }) {
  const client = detail.customer;
  return (
    <div className="space-y-4 text-sm">
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <InfoLigne label="Client" valeur={detail.customer_id} />
        <InfoLigne label="Score fusion" valeur={formatPourcentage(detail.fusion_probability)} />
        <InfoLigne label="Score ML" valeur={formatPourcentage(detail.ml_probability)} />
        <InfoLigne label="Score DL" valeur={formatPourcentage(detail.dl_probability)} />
        <InfoLigne label="Niveau de risque" valeur={label(RISK_LABELS, detail.risk_level)} />
        <InfoLigne label="Classe prédite" valeur={formatBooleen(detail.predicted_class)} />
        <InfoLigne label="Version du modèle" valeur={formatTexte(detail.model_version)} />
        <InfoLigne label="Explications enregistrées" valeur={formatEntier(detail.explanation_count)} />
        <InfoLigne label="Date" valeur={formatDateHeure(detail.created_at)} />
      </dl>

      {detail.available_modalities.length > 0 ? (
        <p className="text-slate-600">
          Modalités disponibles : {detail.available_modalities.join(', ')}
        </p>
      ) : (
        <p className="text-slate-500">
          Aucune modalité exploitable dans le contexte de cette prédiction.
        </p>
      )}

      {client ? (
        <div>
          <p className="mb-2 font-medium text-slate-700">Informations client</p>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <InfoLigne label="Âge" valeur={formatEntier(client.age)} />
            <InfoLigne label="Ancienneté (mois)" valeur={formatEntier(client.tenure)} />
            <InfoLigne label="Facture mensuelle" valeur={formatTexte(formatMontant(client.monthly_charges))} />
            <InfoLigne label="Facture totale" valeur={formatTexte(formatMontant(client.total_charges))} />
            <InfoLigne label="Contrat" valeur={formatTexte(client.contract_type)} />
            <InfoLigne label="Paiement" valeur={formatTexte(client.payment_method)} />
            <InfoLigne label="Internet" valeur={formatTexte(client.internet_service)} />
            <InfoLigne label="Réclamations" valeur={formatEntier(client.number_of_complaints)} />
            <InfoLigne label="Désabonnement (étiquette)" valeur={formatBooleen(client.churn_label)} />
          </dl>
        </div>
      ) : (
        <p className="text-slate-500">Aucune information client disponible pour cette prédiction.</p>
      )}
    </div>
  );
}

function formatMontant(valeur: number | null | undefined): string {
  if (valeur === null || valeur === undefined) return NON_DISPONIBLE;
  return `${new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(valeur)} €`;
}

// --------------------------------------------------------------------
// Formulaire de prédiction
// --------------------------------------------------------------------
function FormulairePrediction({ onTermine }: { onTermine: () => void }) {
  const modelesAsync = useAsync(() => api.listModels({ page: 1, page_size: 200 }), []);
  const modeles: ModelRecord[] = modelesAsync.donnees?.items ?? [];

  const [approche, setApproche] = useState<Approach>('FUSION');
  const [identifiants, setIdentifiants] = useState('');
  const [persist, setPersist] = useState(true);
  const [modeleId, setModeleId] = useState('');
  const [mlModelId, setMlModelId] = useState('');
  const [dlModelId, setDlModelId] = useState('');
  const [fusionModelId, setFusionModelId] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [resultat, setResultat] = useState<PredictionRunResult | null>(null);

  const lireIdentifiants = (): string[] | null => {
    const valeurs = identifiants
      .split(/[\n,;]+/)
      .map((valeur) => valeur.trim())
      .filter((valeur) => valeur !== '');
    return valeurs.length > 0 ? valeurs : null;
  };

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setResultat(null);
    setEnvoi(true);
    try {
      const customerIds = lireIdentifiants();
      let reponse: PredictionRunResult;
      if (approche === 'FUSION') {
        reponse = await api.predictFusion({
          customer_ids: customerIds,
          persist,
          ml_model_id: mlModelId ? Number(mlModelId) : null,
          dl_model_id: dlModelId ? Number(dlModelId) : null,
          fusion_model_id: fusionModelId ? Number(fusionModelId) : null,
        });
      } else {
        const payload = {
          customer_ids: customerIds,
          persist,
          model_id: modeleId ? Number(modeleId) : null,
        };
        reponse = approche === 'ML' ? await api.predictMl(payload) : await api.predictDl(payload);
      }
      setResultat(reponse);
      onTermine();
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setEnvoi(false);
    }
  };

  const optionModele = (modele: ModelRecord) => ({
    value: String(modele.id),
    label: `${modele.name} (${label(ML_ALGORITHM_LABELS, modele.algorithm)})`,
  });

  const modelesMl = modeles.filter((modele) => modele.model_type === 'ML');
  const modelesDl = modeles.filter((modele) => modele.model_type === 'DL');
  const modelesFusion = modeles.filter((modele) => modele.model_type === 'FUSION');

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Paramètres de la prédiction</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4">
            {erreur && <Alert variant="error" title="Prédiction impossible">{erreur}</Alert>}

            <Select
              label="Approche"
              name="approche"
              options={[
                { value: 'ML', label: 'Machine Learning' },
                { value: 'DL', label: 'Deep Learning' },
                { value: 'FUSION', label: 'Fusion ML + DL' },
              ]}
              value={approche}
              onChange={(event) => setApproche(event.target.value as Approach)}
            />

            {approche === 'ML' && (
              <Select
                label="Modèle (facultatif)"
                name="model_id"
                placeholder="Modèle actif par défaut"
                options={modelesMl.map(optionModele)}
                value={modeleId}
                onChange={(event) => setModeleId(event.target.value)}
              />
            )}
            {approche === 'DL' && (
              <Select
                label="Modèle (facultatif)"
                name="model_id"
                placeholder="Modèle actif par défaut"
                options={modelesDl.map(optionModele)}
                value={modeleId}
                onChange={(event) => setModeleId(event.target.value)}
              />
            )}
            {approche === 'FUSION' && (
              <div className="space-y-4">
                <Select
                  label="Modèle ML (facultatif)"
                  name="ml_model_id"
                  placeholder="Modèle ML actif par défaut"
                  options={modelesMl.map(optionModele)}
                  value={mlModelId}
                  onChange={(event) => setMlModelId(event.target.value)}
                />
                <Select
                  label="Modèle DL (facultatif)"
                  name="dl_model_id"
                  placeholder="Modèle DL actif par défaut"
                  options={modelesDl.map(optionModele)}
                  value={dlModelId}
                  onChange={(event) => setDlModelId(event.target.value)}
                />
                <Select
                  label="Modèle de fusion (facultatif)"
                  name="fusion_model_id"
                  placeholder="Modèle de fusion actif par défaut"
                  options={modelesFusion.map(optionModele)}
                  value={fusionModelId}
                  onChange={(event) => setFusionModelId(event.target.value)}
                />
              </div>
            )}

            <div className="flex flex-col gap-1">
              <label htmlFor="identifiants" className="text-sm font-medium text-slate-700">
                Identifiants clients (un par ligne ou séparés par des virgules)
              </label>
              <textarea
                id="identifiants"
                rows={4}
                value={identifiants}
                onChange={(event) => setIdentifiants(event.target.value)}
                placeholder="Laisser vide pour scorer tous les clients disponibles"
                className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
              />
              <span className="text-xs text-slate-500">
                Si le champ est vide, tous les clients disponibles sont traités.
              </span>
            </div>

            <label className="flex items-center gap-2 text-sm text-slate-600">
              <input
                type="checkbox"
                checked={persist}
                onChange={(event) => setPersist(event.target.checked)}
                className="h-4 w-4 rounded border-slate-300"
              />
              Enregistrer les prédictions en base
            </label>

            <Button type="submit" loading={envoi} disabled={envoi}>
              Lancer la prédiction
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Résultat</CardTitle>
        </CardHeader>
        <CardContent>
          {!resultat ? (
            <EmptyState
              titre="Aucun résultat"
              description="Lancez une prédiction pour afficher les scores calculés."
            />
          ) : (
            <ResultatPrediction resultat={resultat} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function ResultatPrediction({ resultat }: { resultat: PredictionRunResult }) {
  return (
    <div className="space-y-4 text-sm">
      <dl className="grid grid-cols-2 gap-3">
        <InfoLigne label="Clients traités" valeur={formatEntier(resultat.count)} />
        {resultat.modality !== undefined && (
          <InfoLigne label="Modalité" valeur={formatTexte(resultat.modality)} />
        )}
        {resultat.strategy !== undefined && (
          <InfoLigne label="Stratégie de fusion" valeur={formatTexte(resultat.strategy)} />
        )}
        {resultat.duration_seconds !== undefined && (
          <InfoLigne label="Durée" valeur={`${formatNombre(resultat.duration_seconds, 2)} s`} />
        )}
        {resultat.alpha !== undefined && (
          <InfoLigne label="Alpha" valeur={formatNombreOuPourcentage(resultat.alpha)} />
        )}
        {resultat.beta !== undefined && (
          <InfoLigne label="Beta" valeur={formatNombreOuPourcentage(resultat.beta)} />
        )}
        {resultat.fallback_count !== undefined && (
          <InfoLigne label="Replis" valeur={formatEntier(resultat.fallback_count)} />
        )}
      </dl>

      {resultat.predictions.length === 0 ? (
        <EmptyState titre="Aucune prédiction renvoyée" />
      ) : (
        <div className="max-h-80 overflow-auto">
          <Table>
            <TableHead>
              <TableRow>
                <TableHeaderCell>Client</TableHeaderCell>
                <TableHeaderCell>Fusion</TableHeaderCell>
                <TableHeaderCell>ML</TableHeaderCell>
                <TableHeaderCell>DL</TableHeaderCell>
                <TableHeaderCell>Niveau</TableHeaderCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {resultat.predictions.map((prediction) => (
                <TableRow key={prediction.id}>
                  <TableCell className="font-medium text-slate-800">{prediction.customer_id}</TableCell>
                  <TableCell>{formatPourcentage(prediction.fusion_probability)}</TableCell>
                  <TableCell>{formatPourcentage(prediction.ml_probability)}</TableCell>
                  <TableCell>{formatPourcentage(prediction.dl_probability)}</TableCell>
                  <TableCell>
                    <Badge variant={varianteRisque(prediction.risk_level)}>
                      {label(RISK_LABELS, prediction.risk_level)}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}

// Les coefficients de fusion (alpha/beta) sont des ratios entre 0 et 1.
function formatNombreOuPourcentage(valeur: number): string {
  return formatPourcentage(valeur, 4);
}
