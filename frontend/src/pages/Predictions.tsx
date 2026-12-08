import { useMemo, useState, type FormEvent } from 'react';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { useSyntheseVocale } from '../hooks/useSyntheseVocale';
import { useNotification } from '../context/NotificationContext';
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
import { ProgressBar } from '../components/ui/ProgressBar';
import { Select } from '../components/ui/Select';
import { StatCard } from '../components/ui/StatCard';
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
  APPROACH_LABELS,
  DIRECTION_LABELS,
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
  Customer,
  Explanation,
  ExplanationSet,
  ModelRecord,
  OrderBy,
  Prediction,
  PredictionDetail,
  PredictionRunResult,
  RiskLevel,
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
  const [selection, setSelection] = useState<string[]>([]);
  const [selectionOuverte, setSelectionOuverte] = useState(false);
  const [persist, setPersist] = useState(true);
  const [modeleId, setModeleId] = useState('');
  const [mlModelId, setMlModelId] = useState('');
  const [dlModelId, setDlModelId] = useState('');
  const [fusionModelId, setFusionModelId] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [resultat, setResultat] = useState<PredictionRunResult | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setResultat(null);
    setEnvoi(true);
    try {
      // Sélection vide = analyse de tous les clients disponibles.
      const customerIds = selection.length > 0 ? selection : null;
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
    <div className="space-y-6">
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

            <div className="space-y-2 rounded-md border border-slate-200 bg-slate-50/60 p-3">
              <p className="text-sm font-medium text-slate-700">Clients à analyser</p>
              <p className="text-sm text-slate-600">
                {selection.length > 0
                  ? `${formatEntier(selection.length)} client(s) sélectionné(s) pour une analyse ciblée.`
                  : 'Aucun client sélectionné : tous les clients disponibles seront analysés.'}
              </p>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => setSelectionOuverte(true)}
                >
                  {selection.length > 0 ? 'Modifier la sélection' : 'Choisir les clients'}
                </Button>
                {selection.length > 0 && (
                  <Button type="button" size="sm" variant="ghost" onClick={() => setSelection([])}>
                    Effacer la sélection
                  </Button>
                )}
              </div>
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

      <Dialog
        open={selectionOuverte}
        onClose={() => setSelectionOuverte(false)}
        title="Sélection des clients à analyser"
        widthClass="max-w-3xl"
      >
        <SelectionClients selection={selection} onChange={setSelection} />
        <div className="mt-4 flex justify-end border-t border-slate-100 pt-4">
          <Button type="button" onClick={() => setSelectionOuverte(false)}>
            Valider la sélection
          </Button>
        </div>
      </Dialog>
    </div>
  );
}

function ResultatPrediction({ resultat }: { resultat: PredictionRunResult }) {
  const [clientOuvert, setClientOuvert] = useState<Prediction | null>(null);
  const [listeOuverte, setListeOuverte] = useState(false);

  const predictions = resultat.predictions;
  const approche = approcheDuResultat(resultat);
  const { repartition, scoreMoyen, total } = agregerPredictions(predictions);
  const partHaute = total > 0 ? repartition.HIGH / total : 0;

  const niveauGlobal: RiskLevel | null =
    total === 0 ? null : partHaute >= 0.5 ? 'HIGH' : partHaute >= 0.2 ? 'MEDIUM' : 'LOW';

  const texteInterpretation = [
    "Interprétation de l'analyse.",
    phraseComment(resultat, approche),
    phraseQuand(resultat),
    `Sur ${formatEntier(total)} client(s) analysé(s), ${formatEntier(repartition.HIGH)} présentent un risque élevé (${formatPourcentage(partHaute)}), ${formatEntier(repartition.MEDIUM)} un risque moyen et ${formatEntier(repartition.LOW)} un risque faible.`,
    conclusionInterpretation(total, repartition.HIGH),
    "Cette interprétation s'appuie sur les scores produits par les modèles et sur les données observées de chaque client. Une contribution ou une corrélation ne constitue pas une preuve de causalité.",
  ].join(' ');

  return (
    <div className="space-y-5 text-sm">
      {/* Bandeau de synthèse */}
      <div className="rounded-xl border border-slate-200 bg-gradient-to-br from-brand-50 via-white to-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Risque moyen estimé
            </p>
            <p className="mt-1 text-4xl font-bold text-slate-800">{formatPourcentage(scoreMoyen)}</p>
            <p className="mt-1 text-slate-500">
              {formatEntier(total)} client(s) analysé(s)
              {resultat.duration_seconds !== undefined
                ? ` · durée ${formatNombre(resultat.duration_seconds, 2)} s`
                : ''}
            </p>
          </div>
          <div className="text-right">
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-slate-500">
              Niveau global
            </p>
            <Badge variant={varianteRisque(niveauGlobal)} className="px-3 py-1 text-sm">
              {niveauGlobal ? label(RISK_LABELS, niveauGlobal) : NON_DISPONIBLE}
            </Badge>
          </div>
        </div>
        <div className="mt-4">
          <ProgressBar
            value={Math.round(partHaute * 100)}
            label={`Part de clients à risque élevé — ${formatPourcentage(partHaute)}`}
          />
        </div>
      </div>

      {/* Indicateurs clés */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard label="Risque élevé" valeur={formatEntier(repartition.HIGH)} accent="rouge" />
        <StatCard label="Risque moyen" valeur={formatEntier(repartition.MEDIUM)} accent="ambre" />
        <StatCard label="Risque faible" valeur={formatEntier(repartition.LOW)} accent="vert" />
        <StatCard label="Score moyen" valeur={formatPourcentage(scoreMoyen)} accent="indigo" />
      </div>

      {/* Répartition visuelle */}
      <div className="space-y-2 rounded-md border border-slate-200 bg-white p-4">
        <p className="font-medium text-slate-800">Répartition par niveau</p>
        <BarreRepartition label="Risque élevé" valeur={repartition.HIGH} total={total} couleur="bg-red-500" />
        <BarreRepartition label="Risque moyen" valeur={repartition.MEDIUM} total={total} couleur="bg-amber-500" />
        <BarreRepartition label="Risque faible" valeur={repartition.LOW} total={total} couleur="bg-emerald-500" />
      </div>

      {/* Paramètres techniques */}
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {resultat.modality !== undefined && (
          <InfoLigne label="Modalité" valeur={formatTexte(resultat.modality)} />
        )}
        {resultat.strategy !== undefined && (
          <InfoLigne label="Stratégie de fusion" valeur={formatTexte(resultat.strategy)} />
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

      {/* Interprétation + lecture vocale */}
      <div className="space-y-3 rounded-md border border-slate-200 bg-slate-50/60 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="font-medium text-slate-800">Interprétation de l'analyse</p>
          <CommandeVocale texte={texteInterpretation} />
        </div>
        <p className="text-slate-600">
          <span className="font-medium text-slate-700">Comment :</span>{' '}
          {phraseComment(resultat, approche)}
        </p>
        <p className="text-slate-600">
          <span className="font-medium text-slate-700">Quand :</span> {phraseQuand(resultat)}
        </p>
        <p className="text-slate-600">
          <span className="font-medium text-slate-700">Résultat :</span> sur {formatEntier(total)}{' '}
          client(s) analysé(s), {formatEntier(repartition.HIGH)} présentent un risque élevé (
          {formatPourcentage(partHaute)}), {formatEntier(repartition.MEDIUM)} un risque moyen et{' '}
          {formatEntier(repartition.LOW)} un risque faible.
        </p>
        <p className="font-medium text-slate-700">{conclusionInterpretation(total, repartition.HIGH)}</p>
        <p className="text-xs text-slate-500">
          L'interprétation s'appuie sur les scores produits par les modèles et sur les données
          observées de chaque client. Une contribution ou une corrélation ne constitue pas une preuve
          de causalité.
        </p>
      </div>

      {total === 0 ? (
        <EmptyState titre="Aucune prédiction renvoyée" />
      ) : (
        <Button size="sm" variant="outline" onClick={() => setListeOuverte(true)}>
          Afficher la liste des clients et le statut de risque ({formatEntier(total)})
        </Button>
      )}

      <Dialog
        open={listeOuverte}
        onClose={() => setListeOuverte(false)}
        title="Clients analysés et statut de risque"
        widthClass="max-w-5xl"
      >
        <TableauResultats
          predictions={predictions}
          resultat={resultat}
          approche={approche}
          onInterpreter={(prediction) => setClientOuvert(prediction)}
        />
      </Dialog>

      <Dialog
        open={clientOuvert !== null}
        onClose={() => setClientOuvert(null)}
        title={clientOuvert ? `Interprétation — client ${clientOuvert.customer_id}` : 'Interprétation'}
      >
        {clientOuvert && (
          <InterpretationClient prediction={clientOuvert} approche={approche} resultat={resultat} />
        )}
      </Dialog>
    </div>
  );
}

// --------------------------------------------------------------------
// Tableau des résultats : filtrage, indicateurs et export CSV / PDF
// --------------------------------------------------------------------
function TableauResultats({
  predictions,
  resultat,
  approche,
  onInterpreter,
}: {
  predictions: Prediction[];
  resultat: PredictionRunResult;
  approche: Approach | null;
  onInterpreter: (prediction: Prediction) => void;
}) {
  const [recherche, setRecherche] = useState('');
  const [niveau, setNiveau] = useState('');
  const { notifier } = useNotification();

  const filtrees = useMemo(() => {
    const terme = recherche.trim().toLowerCase();
    return predictions.filter((prediction) => {
      const okNiveau = !niveau || prediction.risk_level === niveau;
      const okRecherche = !terme || prediction.customer_id.toLowerCase().includes(terme);
      return okNiveau && okRecherche;
    });
  }, [predictions, recherche, niveau]);

  const agregat = agregerPredictions(filtrees);
  const indicateurs = indicateursAnalyse(resultat, approche, agregat);

  const entetes = [
    'Client',
    'Score fusion',
    'Score ML',
    'Score DL',
    'Niveau',
    'Classe prédite',
    'Version du modèle',
    'Date',
  ];
  const lignes = filtrees.map((prediction) => [
    prediction.customer_id,
    formatPourcentage(prediction.fusion_probability),
    formatPourcentage(prediction.ml_probability),
    formatPourcentage(prediction.dl_probability),
    label(RISK_LABELS, prediction.risk_level),
    formatBooleen(prediction.predicted_class),
    formatTexte(prediction.model_version),
    formatDateHeure(prediction.created_at),
  ]);

  const horodatage = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-');
  const nomFichier = `analyse-churn-${horodatage}`;

  const exporterCsv = () => {
    const contenu = [
      ["Export d'analyse de prédiction du désabonnement"],
      ...indicateurs.map(([cle, valeur]) => [cle, valeur]),
      [],
      entetes,
      ...lignes,
    ];
    telechargerFichier(`${nomFichier}.csv`, versLignesCsv(contenu), 'text/csv;charset=utf-8');
    notifier(
      `${formatEntier(filtrees.length)} ligne(s) exportée(s) en CSV le ${formatDateHeure(new Date().toISOString())}.`,
      { variant: 'success', titre: 'Export CSV terminé' },
    );
  };

  const exporterPdf = () => {
    const blocIndicateurs = `<div class="indicateurs">${indicateurs
      .map(([cle, valeur]) => `<div class="indicateur">${cle}<b>${valeur}</b></div>`)
      .join('')}</div>`;
    const ouverture = imprimerPdf(
      "Analyse de prédiction du désabonnement — résultats par client",
      blocIndicateurs,
      entetes,
      lignes.map((ligne) => ligne.map(String)),
    );
    if (ouverture) {
      notifier(
        `${formatEntier(filtrees.length)} ligne(s) prête(s) pour l'export PDF le ${formatDateHeure(new Date().toISOString())}.`,
        { variant: 'success', titre: 'Export PDF prêt' },
      );
    } else {
      notifier(
        "Impossible d'ouvrir la fenêtre d'impression. Autorisez les fenêtres pop-up puis réessayez.",
        { variant: 'error', titre: 'Export PDF bloqué' },
      );
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-[12rem] flex-1">
          <Input
            label="Filtrer par client"
            name="filtre_client"
            value={recherche}
            placeholder="Ex. : C-1001"
            onChange={(event) => setRecherche(event.target.value)}
          />
        </div>
        <div className="min-w-[12rem]">
          <Select
            label="Filtrer par niveau"
            name="filtre_niveau_dialog"
            placeholder="Tous les niveaux"
            options={OPTIONS_NIVEAU}
            value={niveau}
            onChange={(event) => setNiveau(event.target.value)}
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              setRecherche('');
              setNiveau('');
            }}
          >
            Réinitialiser
          </Button>
          <Button size="sm" variant="secondary" onClick={exporterCsv}>
            Exporter en CSV
          </Button>
          <Button size="sm" variant="secondary" onClick={exporterPdf}>
            Exporter en PDF
          </Button>
        </div>
      </div>

      <div className="rounded-md border border-slate-200 bg-slate-50/60 px-3 py-2 text-xs text-slate-600">
        <span className="font-medium text-slate-700">
          {formatEntier(filtrees.length)} / {formatEntier(predictions.length)}
        </span>{' '}
        client(s) affiché(s) — risque élevé : {formatEntier(agregat.repartition.HIGH)}, moyen :{' '}
        {formatEntier(agregat.repartition.MEDIUM)}, faible : {formatEntier(agregat.repartition.LOW)},
        score moyen : {formatPourcentage(agregat.scoreMoyen)}.
      </div>

      <div className="max-h-[55vh] overflow-auto">
        <Table>
          <TableHead>
            <TableRow>
              <TableHeaderCell>Client</TableHeaderCell>
              <TableHeaderCell>Fusion</TableHeaderCell>
              <TableHeaderCell>ML</TableHeaderCell>
              <TableHeaderCell>DL</TableHeaderCell>
              <TableHeaderCell>Niveau</TableHeaderCell>
              <TableHeaderCell>Interprétation</TableHeaderCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {filtrees.map((prediction) => (
              <TableRow key={prediction.customer_id}>
                <TableCell className="font-medium text-slate-800">{prediction.customer_id}</TableCell>
                <TableCell>{formatPourcentage(prediction.fusion_probability)}</TableCell>
                <TableCell>{formatPourcentage(prediction.ml_probability)}</TableCell>
                <TableCell>{formatPourcentage(prediction.dl_probability)}</TableCell>
                <TableCell>
                  <Badge variant={varianteRisque(prediction.risk_level)}>
                    {label(RISK_LABELS, prediction.risk_level)}
                  </Badge>
                </TableCell>
                <TableCell>
                  <Button size="sm" variant="outline" onClick={() => onInterpreter(prediction)}>
                    Interpréter
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        {filtrees.length === 0 && (
          <EmptyState
            titre="Aucun client"
            description="Aucun client ne correspond aux filtres appliqués."
          />
        )}
      </div>
    </div>
  );
}

// --------------------------------------------------------------------
// Lecture vocale de l'interprétation (voix au choix)
// --------------------------------------------------------------------
function CommandeVocale({ texte }: { texte: string }) {
  const { supporte, voix, setVoix, voixDisponibles, enLecture, parler, arreter } = useSyntheseVocale();

  if (!supporte) {
    return (
      <span className="text-xs text-slate-400">
        Lecture vocale non prise en charge par ce navigateur.
      </span>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      {voixDisponibles.length > 1 && (
        <select
          aria-label="Choix de la voix"
          value={voix}
          onChange={(event) => setVoix(event.target.value)}
          className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 focus:border-brand-500 focus:outline-none"
        >
          {voixDisponibles.map((item) => (
            <option key={item.name} value={item.name}>
              {item.name} ({item.lang})
            </option>
          ))}
        </select>
      )}
      {enLecture ? (
        <Button size="sm" variant="outline" onClick={arreter}>
          Arrêter la lecture
        </Button>
      ) : (
        <Button size="sm" variant="outline" onClick={() => parler(texte)}>
          Écouter l'interprétation
        </Button>
      )}
    </div>
  );
}

function BarreRepartition({
  label: libelle,
  valeur,
  total,
  couleur,
}: {
  label: string;
  valeur: number;
  total: number;
  couleur: string;
}) {
  const pourcentage = total > 0 ? Math.round((valeur / total) * 100) : 0;
  return (
    <div className="flex items-center gap-3">
      <span className="w-28 shrink-0 text-slate-600">{libelle}</span>
      <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-100">
        <div className={`h-full rounded-full ${couleur} transition-all`} style={{ width: `${pourcentage}%` }} />
      </div>
      <span className="w-28 shrink-0 text-right text-slate-500">
        {formatEntier(valeur)} ({pourcentage} %)
      </span>
    </div>
  );
}

// --------------------------------------------------------------------
// Sélection des clients (cases à cocher)
// --------------------------------------------------------------------
function SelectionClients({
  selection,
  onChange,
}: {
  selection: string[];
  onChange: (ids: string[]) => void;
}) {
  const [page, setPage] = useState(1);
  const [recherche, setRecherche] = useState('');

  const clientsAsync = useAsync(
    () =>
      api.listCustomers({
        page,
        page_size: 20,
        search: recherche.trim() || undefined,
      }),
    [page, recherche],
  );

  const selectionSet = new Set(selection);
  const clients = clientsAsync.donnees?.items ?? [];
  const pageEntiereSelectionnee =
    clients.length > 0 && clients.every((client) => selectionSet.has(client.customer_id));

  const basculerClient = (customerId: string) => {
    const suivant = new Set(selectionSet);
    if (suivant.has(customerId)) suivant.delete(customerId);
    else suivant.add(customerId);
    onChange(Array.from(suivant));
  };

  const basculerPage = () => {
    const suivant = new Set(selectionSet);
    if (pageEntiereSelectionnee) clients.forEach((client) => suivant.delete(client.customer_id));
    else clients.forEach((client) => suivant.add(client.customer_id));
    onChange(Array.from(suivant));
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-slate-600">
          {selection.length > 0 ? (
            <>
              <span className="font-medium text-slate-800">{formatEntier(selection.length)}</span>{' '}
              client(s) sélectionné(s) pour l'analyse ciblée.
            </>
          ) : (
            'Aucun client sélectionné : tous les clients disponibles seront analysés.'
          )}
        </p>
        {selection.length > 0 && (
          <Button size="sm" variant="ghost" onClick={() => onChange([])}>
            Effacer la sélection
          </Button>
        )}
      </div>

      <Input
        label="Rechercher un client"
        name="recherche_clients"
        value={recherche}
        placeholder="Ex. : C-1001"
        onChange={(event) => {
          setRecherche(event.target.value);
          setPage(1);
        }}
      />

      {clientsAsync.chargement && <Chargement hauteur="h-24" />}
      {clientsAsync.erreur && (
        <Alert variant="error" title="Chargement impossible">
          {clientsAsync.erreur}
        </Alert>
      )}
      {!clientsAsync.chargement && !clientsAsync.erreur && clients.length === 0 && (
        <EmptyState
          titre="Aucun client"
          description="Aucun client ne correspond à la recherche."
        />
      )}

      {clients.length > 0 && (
        <>
          <div className="max-h-64 overflow-auto rounded-md border border-slate-100">
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell className="w-10">
                    <input
                      type="checkbox"
                      aria-label="Sélectionner les clients de cette page"
                      checked={pageEntiereSelectionnee}
                      onChange={basculerPage}
                      className="h-4 w-4 rounded border-slate-300"
                    />
                  </TableHeaderCell>
                  <TableHeaderCell>Client</TableHeaderCell>
                  <TableHeaderCell>Contrat</TableHeaderCell>
                  <TableHeaderCell>Ancienneté</TableHeaderCell>
                  <TableHeaderCell>Réclamations</TableHeaderCell>
                  <TableHeaderCell>Étiquette</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {clients.map((client) => (
                  <TableRow key={client.id}>
                    <TableCell>
                      <input
                        type="checkbox"
                        aria-label={`Sélectionner ${client.customer_id}`}
                        checked={selectionSet.has(client.customer_id)}
                        onChange={() => basculerClient(client.customer_id)}
                        className="h-4 w-4 rounded border-slate-300"
                      />
                    </TableCell>
                    <TableCell className="font-medium text-slate-800">{client.customer_id}</TableCell>
                    <TableCell>{formatTexte(client.contract_type)}</TableCell>
                    <TableCell>{formatEntier(client.tenure)}</TableCell>
                    <TableCell>{formatEntier(client.number_of_complaints)}</TableCell>
                    <TableCell>
                      <Badge variant={client.churn_label ? 'danger' : 'neutral'}>
                        {formatBooleen(client.churn_label)}
                      </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          {clientsAsync.donnees && <Pagination meta={clientsAsync.donnees.meta} onChange={setPage} />}
        </>
      )}
    </div>
  );
}

// --------------------------------------------------------------------
// Interprétation d'une prédiction (comment / pourquoi / quand)
// --------------------------------------------------------------------
function InterpretationClient({
  prediction,
  approche,
  resultat,
}: {
  prediction: Prediction;
  approche: Approach | null;
  resultat: PredictionRunResult;
}) {
  const client = prediction.customer ?? null;
  const score =
    prediction.fusion_probability ?? prediction.ml_probability ?? prediction.dl_probability;
  const facteurs = facteursObserves(client);

  const [explications, setExplications] = useState<ExplanationSet | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [chargement, setChargement] = useState(false);

  const persistant =
    typeof prediction.id === 'number' && Number.isInteger(prediction.id) && prediction.id > 0;

  const chargerExplications = async () => {
    setErreur(null);
    setChargement(true);
    try {
      setExplications(await api.generateExplanations(prediction.id, 5));
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setChargement(false);
    }
  };

  return (
    <div className="space-y-5 text-sm">
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <InfoLigne label="Client" valeur={prediction.customer_id} />
        <InfoLigne label="Score" valeur={formatPourcentage(score)} />
        <InfoLigne label="Niveau de risque" valeur={label(RISK_LABELS, prediction.risk_level)} />
        <InfoLigne
          label="Classe prédite (désabonnement)"
          valeur={formatBooleen(prediction.predicted_class)}
        />
        <InfoLigne label="Approche" valeur={approche ? APPROACH_LABELS[approche] : NON_DISPONIBLE} />
        <InfoLigne label="Date de calcul" valeur={formatDateHeure(prediction.created_at)} />
      </dl>

      <section>
        <p className="font-medium text-slate-700">Comment ce score est obtenu</p>
        <p className="text-slate-600">{phraseComment(resultat, approche)}</p>
      </section>

      <section>
        <p className="font-medium text-slate-700">Pourquoi ce résultat</p>
        {client ? (
          <>
            <p className="text-slate-600">
              Le modèle s'appuie sur les données structurées du client (et, le cas échéant, sur ses
              textes). Variables observées pour ce client :
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-600">
              {facteurs.length > 0 ? (
                facteurs.map((facteur) => <li key={facteur}>{facteur}</li>)
              ) : (
                <li>Aucune variable structurée renseignée.</li>
              )}
            </ul>
            <p className="mt-2 text-xs text-slate-500">
              Lecture : {interpretationNiveau(prediction.risk_level)}
            </p>
          </>
        ) : (
          <p className="text-slate-500">
            Aucune donnée structurée n'est disponible pour ce client ; le score repose uniquement sur
            ses textes (le cas échéant).
          </p>
        )}
      </section>

      <section className="space-y-2">
        <p className="font-medium text-slate-700">Détail des contributions du modèle (optionnel)</p>
        <p className="text-slate-600">
          Calculez l'explication détaillée pour voir les variables (ML) ou les mots (DL) qui ont pesé
          sur ce score.
        </p>
        {erreur && <Alert variant="error">{erreur}</Alert>}
        {persistant ? (
          <Button size="sm" variant="outline" loading={chargement} onClick={chargerExplications}>
            Calculer l'explication détaillée
          </Button>
        ) : (
          <Alert variant="warning">
            Cette prédiction n'a pas été enregistrée : l'explication détaillée nécessite de la
            persister (cochez « Enregistrer les prédictions en base »).
          </Alert>
        )}
        {explications && <ListeContributions ensemble={explications} />}
      </section>

      <Alert variant="info">
        Les contributions décrivent l'influence des variables sur le score du modèle ; elles ne
        constituent pas une preuve de causalité.
      </Alert>
    </div>
  );
}

function ListeContributions({ ensemble }: { ensemble: ExplanationSet }) {
  const ml = [...ensemble.ml_explanations]
    .sort((a, b) => Math.abs(b.feature_contribution ?? 0) - Math.abs(a.feature_contribution ?? 0))
    .slice(0, 5);
  const dl = [...ensemble.dl_explanations]
    .sort(
      (a, b) =>
        (b.feature_contribution ?? Number.NEGATIVE_INFINITY) -
        (a.feature_contribution ?? Number.NEGATIVE_INFINITY),
    )
    .slice(0, 5);

  if (ml.length === 0 && dl.length === 0 && ensemble.fusion_explanations.length === 0) {
    return (
      <p className="text-slate-500">
        Aucune contribution n'a pu être calculée (données ou modèle indisponibles).
      </p>
    );
  }

  return (
    <div className="space-y-3">
      {ml.length > 0 && <BlocContributions titre="Variables les plus influentes (ML / SHAP)" items={ml} />}
      {dl.length > 0 && <BlocContributions titre="Mots les plus influents (DL)" items={dl} />}
      {ensemble.fusion_explanations.length > 0 && (
        <BlocContributions titre="Répartition ML / DL (fusion)" items={ensemble.fusion_explanations} />
      )}
    </div>
  );
}

function BlocContributions({ titre, items }: { titre: string; items: Explanation[] }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{titre}</p>
      <ul className="mt-1 space-y-1">
        {items.map((item) => {
          const direction =
            typeof item.explanation_details?.direction === 'string'
              ? item.explanation_details.direction
              : null;
          return (
            <li
              key={item.id}
              className="flex items-center justify-between gap-3 border-b border-slate-100 py-1 last:border-0"
            >
              <span className="text-slate-700">{item.feature_name}</span>
              <span className="text-slate-500">
                {formatNombre(item.feature_contribution, 4)}
                {direction ? ` — ${DIRECTION_LABELS[direction] ?? direction}` : ''}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

// --------------------------------------------------------------------
// Aides à l'interprétation
// --------------------------------------------------------------------
function approcheDuResultat(resultat: PredictionRunResult): Approach | null {
  if (resultat.modality === 'ML') return 'ML';
  if (resultat.modality === 'DL') return 'DL';
  if (resultat.strategy !== undefined || resultat.models?.fusion) return 'FUSION';
  return null;
}

function phraseComment(resultat: PredictionRunResult, approche: Approach | null): string {
  const morceaux: string[] = [];
  morceaux.push(
    `le score est produit par l'approche « ${approche ? APPROACH_LABELS[approche] : 'modèle de prédiction'} ».`,
  );

  if (resultat.model) {
    morceaux.push(
      `Modèle : ${label(ML_ALGORITHM_LABELS, resultat.model.algorithm)} (version ${formatTexte(
        resultat.model.version,
      )}).`,
    );
  } else if (resultat.models) {
    const details: string[] = [];
    if (resultat.models.ml) {
      details.push(
        `ML ${label(ML_ALGORITHM_LABELS, resultat.models.ml.algorithm)} (v${resultat.models.ml.version})`,
      );
    }
    if (resultat.models.dl) {
      details.push(
        `DL ${label(ML_ALGORITHM_LABELS, resultat.models.dl.algorithm)} (v${resultat.models.dl.version})`,
      );
    }
    if (resultat.models.fusion) {
      details.push(
        `fusion ${label(ML_ALGORITHM_LABELS, resultat.models.fusion.algorithm)} (v${resultat.models.fusion.version})`,
      );
    }
    if (details.length > 0) morceaux.push(`Modèles : ${details.join(', ')}.`);
  }

  if (resultat.strategy) {
    let texte = `La fusion combine le score ML et le score DL (stratégie « ${label(
      ML_ALGORITHM_LABELS,
      resultat.strategy,
    )} »`;
    if (resultat.alpha !== undefined && resultat.beta !== undefined) {
      texte += `, poids α = ${formatNombre(resultat.alpha, 2)}, β = ${formatNombre(resultat.beta, 2)}`;
    }
    texte += ').';
    morceaux.push(texte);
  }

  morceaux.push(
    'Le score est une probabilité entre 0 et 1 : plus il est proche de 1, plus le risque de désabonnement estimé est élevé.',
  );
  return morceaux.join(' ');
}

function phraseQuand(resultat: PredictionRunResult): string {
  const premier = resultat.predictions[0];
  const date = premier ? formatDateHeure(premier.created_at) : NON_DISPONIBLE;
  const version =
    premier?.model_version != null ? ` Version du modèle : ${formatTexte(premier.model_version)}.` : '';
  const duree =
    resultat.duration_seconds !== undefined
      ? ` Durée du calcul : ${formatNombre(resultat.duration_seconds, 2)} s.`
      : '';
  return `le résultat a été calculé le ${date}.${version}${duree}`;
}

function conclusionInterpretation(total: number, haute: number): string {
  if (total === 0) return 'Aucun client n\u2019a pu être analysé.';
  if (haute === 0)
    return 'Aucun client ne présente un risque élevé : aucune action prioritaire n\u2019est requise.';
  return `${formatEntier(haute)} client(s) à risque élevé à prioriser (relance préventive ou offre de fidélisation).`;
}

function facteursObserves(client: Customer | null | undefined): string[] {
  if (!client) return [];
  const facteurs: string[] = [];
  if (client.contract_type) facteurs.push(`Type de contrat : ${client.contract_type}`);
  if (client.tenure !== null && client.tenure !== undefined) {
    facteurs.push(`Ancienneté : ${formatEntier(client.tenure)} mois`);
  }
  if (client.number_of_complaints !== null && client.number_of_complaints !== undefined) {
    facteurs.push(`Réclamations enregistrées : ${formatEntier(client.number_of_complaints)}`);
  }
  if (client.monthly_charges !== null && client.monthly_charges !== undefined) {
    facteurs.push(`Facture mensuelle : ${formatNombre(client.monthly_charges, 2)} €`);
  }
  if (client.internet_service) facteurs.push(`Service Internet : ${client.internet_service}`);
  if (client.payment_method) facteurs.push(`Mode de paiement : ${client.payment_method}`);
  if (client.age !== null && client.age !== undefined) {
    facteurs.push(`Âge : ${formatEntier(client.age)} ans`);
  }
  return facteurs;
}

function interpretationNiveau(niveau: RiskLevel | null | undefined): string {
  if (niveau === 'HIGH') return 'risque élevé — contacter le client en priorité.';
  if (niveau === 'MEDIUM') return 'risque modéré — une relance préventive est conseillée.';
  if (niveau === 'LOW') return 'risque faible — aucune action urgente.';
  return NON_DISPONIBLE;
}

// Les coefficients de fusion (alpha/beta) sont des ratios entre 0 et 1.
function formatNombreOuPourcentage(valeur: number): string {
  return formatPourcentage(valeur, 4);
}

// --------------------------------------------------------------------
// Agrégation et export des résultats
// --------------------------------------------------------------------
interface AgregatPredictions {
  repartition: { HIGH: number; MEDIUM: number; LOW: number };
  scoreMoyen: number;
  total: number;
}

function agregerPredictions(predictions: Prediction[]): AgregatPredictions {
  const repartition = { HIGH: 0, MEDIUM: 0, LOW: 0 };
  let somme = 0;
  let compte = 0;
  for (const prediction of predictions) {
    if (prediction.risk_level === 'HIGH') repartition.HIGH += 1;
    else if (prediction.risk_level === 'MEDIUM') repartition.MEDIUM += 1;
    else if (prediction.risk_level === 'LOW') repartition.LOW += 1;
    const score =
      prediction.fusion_probability ?? prediction.ml_probability ?? prediction.dl_probability;
    if (typeof score === 'number' && Number.isFinite(score)) {
      somme += score;
      compte += 1;
    }
  }
  return {
    repartition,
    scoreMoyen: compte > 0 ? somme / compte : 0,
    total: predictions.length,
  };
}

function indicateursAnalyse(
  resultat: PredictionRunResult,
  approche: Approach | null,
  agregat: AgregatPredictions,
): [string, string][] {
  const indicateurs: [string, string][] = [
    ["Date de l'export", formatDateHeure(new Date().toISOString())],
    ['Approche', approche ? APPROACH_LABELS[approche] : NON_DISPONIBLE],
    ['Clients analysés', formatEntier(agregat.total)],
    ['Risque élevé', formatEntier(agregat.repartition.HIGH)],
    ['Risque moyen', formatEntier(agregat.repartition.MEDIUM)],
    ['Risque faible', formatEntier(agregat.repartition.LOW)],
    ['Score moyen', formatPourcentage(agregat.scoreMoyen)],
  ];
  if (resultat.modality !== undefined) {
    indicateurs.push(['Modalité', formatTexte(resultat.modality)]);
  }
  if (resultat.strategy !== undefined) {
    indicateurs.push(['Stratégie de fusion', formatTexte(resultat.strategy)]);
  }
  if (resultat.alpha !== undefined) {
    indicateurs.push(['Alpha', formatNombre(resultat.alpha, 4)]);
  }
  if (resultat.beta !== undefined) {
    indicateurs.push(['Beta', formatNombre(resultat.beta, 4)]);
  }
  if (resultat.duration_seconds !== undefined) {
    indicateurs.push(['Durée (s)', formatNombre(resultat.duration_seconds, 2)]);
  }
  return indicateurs;
}

function versLignesCsv(lignes: (string | number)[][]): string {
  return lignes
    .map((ligne) =>
      ligne
        .map((cellule) => {
          const texte = String(cellule ?? '');
          if (/[";\n]/.test(texte)) return `"${texte.replace(/"/g, '""')}"`;
          return texte;
        })
        .join(';'),
    )
    .join('\r\n');
}

function telechargerFichier(nom: string, contenu: string, type: string): void {
  const blob = new Blob(['\uFEFF', contenu], { type });
  const url = URL.createObjectURL(blob);
  const lien = document.createElement('a');
  lien.href = url;
  lien.download = nom;
  document.body.appendChild(lien);
  lien.click();
  document.body.removeChild(lien);
  URL.revokeObjectURL(url);
}

function echapperHtml(texte: string): string {
  return texte
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function imprimerPdf(
  titre: string,
  blocIndicateurs: string,
  entetes: string[],
  lignes: string[][],
): boolean {
  const fenetre = window.open('', '_blank');
  if (!fenetre) return false;

  const enteteHtml = entetes.map((entete) => `<th>${echapperHtml(entete)}</th>`).join('');
  const corpsHtml = lignes
    .map(
      (ligne) =>
        `<tr>${ligne.map((cellule) => `<td>${echapperHtml(cellule)}</td>`).join('')}</tr>`,
    )
    .join('');
  const horodatage = echapperHtml(formatDateHeure(new Date().toISOString()));

  const html = `<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<title>${echapperHtml(titre)}</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 24px; color: #1e293b; }
  h1 { font-size: 18px; margin: 0 0 4px; }
  .sous-titre { font-size: 12px; color: #64748b; margin-bottom: 16px; }
  .indicateurs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .indicateur { border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px 12px; font-size: 12px; color: #475569; min-width: 150px; }
  .indicateur b { display: block; margin-top: 2px; font-size: 14px; color: #0f172a; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { border: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }
  th { background: #f1f5f9; color: #334155; }
  tr:nth-child(even) td { background: #f8fafc; }
  footer { margin-top: 16px; font-size: 11px; color: #94a3b8; }
  @media print { body { margin: 12mm; } }
</style>
</head>
<body>
  <h1>${echapperHtml(titre)}</h1>
  <p class="sous-titre">Export généré le ${horodatage}</p>
  ${blocIndicateurs}
  <table>
    <thead><tr>${enteteHtml}</tr></thead>
    <tbody>${corpsHtml}</tbody>
  </table>
  <footer>Document généré automatiquement par l'application de prédiction du désabonnement — les scores sont des estimations et ne constituent pas une preuve de causalité.</footer>
  <script>window.addEventListener('load', function () { window.print(); });</script>
</body>
</html>`;

  fenetre.document.write(html);
  fenetre.document.close();
  fenetre.focus();
  return true;
}
