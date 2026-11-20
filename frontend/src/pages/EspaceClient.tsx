import { useState, type FormEvent } from 'react';
import { api, messageErreur } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { Alert } from '../components/ui/Alert';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { EmptyState } from '../components/ui/EmptyState';
import { InfoLigne } from '../components/ui/InfoLigne';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { StatCard } from '../components/ui/StatCard';
import { Tabs } from '../components/ui/Tabs';
import { Textarea } from '../components/ui/Textarea';
import { TEXT_TYPE_LABELS, label } from '../lib/labels';
import {
  formatDateHeure,
  formatEntier,
  formatNombre,
  formatTexte,
  NON_DISPONIBLE,
} from '../lib/format';
import type { ClientDashboard, ClientProfile, CustomerText, TextType } from '../types';

const OPTIONS_TYPE_TEXTE = [
  { value: 'REVIEW', label: 'Avis' },
  { value: 'COMPLAINT', label: 'Réclamation' },
  { value: 'SUPPORT_TICKET', label: 'Ticket de support' },
];

/**
 * Espace client : informations d'abonnement et retours.
 * Aucun score de risque ni probabilité n'est exposé ici (réservé aux analystes).
 */
export function EspaceClient() {
  const [onglet, setOnglet] = useState('tableau');

  return (
    <div className="space-y-6">
      <Tabs
        items={[
          { key: 'tableau', label: 'Mon tableau de bord' },
          { key: 'profil', label: 'Mon profil' },
          { key: 'retours', label: 'Mes retours' },
        ]}
        value={onglet}
        onChange={setOnglet}
      />

      {onglet === 'tableau' && <TableauClient />}
      {onglet === 'profil' && <ProfilClient />}
      {onglet === 'retours' && <RetoursClient />}
    </div>
  );
}

function TableauClient() {
  const donneesAsync = useAsync(() => api.clientDashboard(), []);

  if (donneesAsync.chargement) return <Chargement />;
  if (donneesAsync.erreur) {
    return <Alert variant="error" title="Chargement impossible">{donneesAsync.erreur}</Alert>;
  }
  if (!donneesAsync.donnees) return <EmptyState titre="Aucune donnée disponible" />;

  const donnees: ClientDashboard = donneesAsync.donnees;
  const abonnement = donnees.subscription;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
        <StatCard label="Compte" valeur={donnees.full_name} />
        <StatCard label="Identifiant client" valeur={donnees.customer_id ?? NON_DISPONIBLE} />
        <StatCard label="Retours déposés" valeur={formatEntier(donnees.text_count)} accent="indigo" />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Mon abonnement</CardTitle>
        </CardHeader>
        <CardContent>
          {!abonnement ? (
            <EmptyState
              titre="Aucun abonnement associé"
              description="Aucune information d'abonnement n'est disponible pour votre compte."
            />
          ) : (
            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <InfoLigne label="Contrat" valeur={formatTexte(abonnement.contrat)} />
              <InfoLigne label="Moyen de paiement" valeur={formatTexte(abonnement.moyen_de_paiement)} />
              <InfoLigne label="Service Internet" valeur={formatTexte(abonnement.service_internet)} />
              <InfoLigne label="Ancienneté (mois)" valeur={formatEntier(abonnement.anciennete_mois)} />
              <InfoLigne label="Facture mensuelle" valeur={formatNombre(abonnement.facture_mensuelle, 2)} />
              <InfoLigne label="Facture totale" valeur={formatNombre(abonnement.facture_totale, 2)} />
              <InfoLigne
                label="Réclamations"
                valeur={formatEntier(abonnement.nombre_de_reclamations)}
              />
            </dl>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Mes retours récents</CardTitle>
        </CardHeader>
        <CardContent>
          {donnees.recent_texts.length === 0 ? (
            <EmptyState
              titre="Aucun retour"
              description="Vous n'avez pas encore déposé de retour."
            />
          ) : (
            <ul className="space-y-2">
              {donnees.recent_texts.map((texte) => (
                <li key={texte.id} className="rounded-md border border-slate-200 px-3 py-2">
                  <div className="mb-1 flex items-center justify-between">
                    <Badge variant="brand">{label(TEXT_TYPE_LABELS, texte.text_type)}</Badge>
                    <span className="text-xs text-slate-400">{formatDateHeure(texte.created_at)}</span>
                  </div>
                  <p className="whitespace-pre-line text-sm text-slate-700">{texte.text_content}</p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function ProfilClient() {
  const profilAsync = useAsync(() => api.clientProfile(), []);

  if (profilAsync.chargement) return <Chargement />;
  if (profilAsync.erreur) {
    return <Alert variant="error" title="Chargement impossible">{profilAsync.erreur}</Alert>;
  }
  if (!profilAsync.donnees) return <EmptyState titre="Aucune donnée disponible" />;

  return (
    <FormulaireProfil
      profil={profilAsync.donnees}
      onEnregistre={() => profilAsync.recharger()}
    />
  );
}

function FormulaireProfil({
  profil,
  onEnregistre,
}: {
  profil: ClientProfile;
  onEnregistre: () => void;
}) {
  const [age, setAge] = useState(versTexte(profil.age));
  const [genre, setGenre] = useState(profil.gender ?? '');
  const [anciennete, setAnciennete] = useState(versTexte(profil.tenure));
  const [factureMensuelle, setFactureMensuelle] = useState(versTexte(profil.monthly_charges));
  const [factureTotale, setFactureTotale] = useState(versTexte(profil.total_charges));
  const [contrat, setContrat] = useState(profil.contract_type ?? '');
  const [paiement, setPaiement] = useState(profil.payment_method ?? '');
  const [internet, setInternet] = useState(profil.internet_service ?? '');
  const [reclamations, setReclamations] = useState(versTexte(profil.number_of_complaints));
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [succes, setSucces] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setSucces(null);
    setEnvoi(true);
    try {
      await api.updateClientProfile({
        age: versEntier(age),
        gender: texteOuNull(genre),
        tenure: versNombre(anciennete),
        monthly_charges: versNombre(factureMensuelle),
        total_charges: versNombre(factureTotale),
        contract_type: texteOuNull(contrat),
        payment_method: texteOuNull(paiement),
        internet_service: texteOuNull(internet),
        number_of_complaints: versEntier(reclamations),
      });
      setSucces('Profil mis à jour avec succès.');
      onEnregistre();
    } catch (error: unknown) {
      setErreur(messageErreur(error));
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Mes informations</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-4">
          {erreur && <Alert variant="error" title="Enregistrement impossible">{erreur}</Alert>}
          {succes && <Alert variant="success">{succes}</Alert>}

          <p className="text-sm text-slate-500">
            Identifiant client : <span className="font-medium text-slate-700">{profil.customer_id}</span>
          </p>

          <div className="grid gap-3 sm:grid-cols-2">
            <Input label="Âge" name="age" type="number" min="0" max="120" value={age} onChange={(event) => setAge(event.target.value)} />
            <Input label="Genre" name="gender" value={genre} onChange={(event) => setGenre(event.target.value)} />
            <Input label="Ancienneté (mois)" name="tenure" type="number" min="0" step="1" value={anciennete} onChange={(event) => setAnciennete(event.target.value)} />
            <Input label="Facture mensuelle" name="monthly_charges" type="number" min="0" step="0.01" value={factureMensuelle} onChange={(event) => setFactureMensuelle(event.target.value)} />
            <Input label="Facture totale" name="total_charges" type="number" min="0" step="0.01" value={factureTotale} onChange={(event) => setFactureTotale(event.target.value)} />
            <Input label="Nombre de réclamations" name="number_of_complaints" type="number" min="0" value={reclamations} onChange={(event) => setReclamations(event.target.value)} />
            <Input label="Contrat" name="contract_type" value={contrat} onChange={(event) => setContrat(event.target.value)} />
            <Input label="Moyen de paiement" name="payment_method" value={paiement} onChange={(event) => setPaiement(event.target.value)} />
            <Input label="Service Internet" name="internet_service" value={internet} onChange={(event) => setInternet(event.target.value)} />
          </div>

          <Button type="submit" loading={envoi} disabled={envoi}>
            Enregistrer
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

function RetoursClient() {
  const textesAsync = useAsync(() => api.clientTexts(), []);
  const [type, setType] = useState<TextType>('REVIEW');
  const [contenu, setContenu] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);
  const [succes, setSucces] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreur(null);
    setSucces(null);
    if (contenu.trim().length < 3) {
      setErreur('Le texte doit comporter au moins 3 caractères.');
      return;
    }
    setEnvoi(true);
    try {
      await api.createClientText({ text_content: contenu.trim(), text_type: type });
      setContenu('');
      setSucces('Retour transmis avec succès.');
      textesAsync.recharger();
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
          <CardTitle>Mes retours</CardTitle>
        </CardHeader>
        <CardContent>
          {textesAsync.chargement && <Chargement />}
          {textesAsync.erreur && <Alert variant="error">{textesAsync.erreur}</Alert>}
          {!textesAsync.chargement &&
            !textesAsync.erreur &&
            textesAsync.donnees?.length === 0 && (
              <EmptyState
                titre="Aucun retour"
                description="Vous n'avez pas encore déposé de retour."
              />
            )}
          {textesAsync.donnees && textesAsync.donnees.length > 0 && (
            <ul className="space-y-2">
              {textesAsync.donnees.map((texte: CustomerText) => (
                <li key={texte.id} className="rounded-md border border-slate-200 px-3 py-2">
                  <div className="mb-1 flex items-center justify-between">
                    <Badge variant="brand">{label(TEXT_TYPE_LABELS, texte.text_type)}</Badge>
                    <span className="text-xs text-slate-400">{formatDateHeure(texte.created_at)}</span>
                  </div>
                  <p className="whitespace-pre-line text-sm text-slate-700">{texte.text_content}</p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Déposer un retour</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4">
            {erreur && <Alert variant="error">{erreur}</Alert>}
            {succes && <Alert variant="success">{succes}</Alert>}
            <Select
              label="Type de retour"
              name="text_type"
              options={OPTIONS_TYPE_TEXTE}
              value={type}
              onChange={(event) => setType(event.target.value as TextType)}
            />
            <Textarea
              label="Votre message"
              name="text_content"
              rows={4}
              value={contenu}
              onChange={(event) => setContenu(event.target.value)}
              placeholder="Partagez votre avis, une réclamation ou une demande d'assistance…"
            />
            <Button type="submit" loading={envoi} disabled={envoi}>
              Envoyer
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

// --------------------------------------------------------------------
// Utilitaires de conversion (champ texte -> valeur numérique ou null)
// --------------------------------------------------------------------
function versTexte(valeur: number | null | undefined): string {
  return valeur === null || valeur === undefined ? '' : String(valeur);
}

function versNombre(valeur: string): number | null {
  const brut = valeur.trim();
  if (brut === '') return null;
  const nombre = Number(brut);
  return Number.isFinite(nombre) ? nombre : null;
}

function versEntier(valeur: string): number | null {
  const nombre = versNombre(valeur);
  return nombre === null ? null : Math.trunc(nombre);
}

function texteOuNull(valeur: string): string | null {
  const brut = valeur.trim();
  return brut === '' ? null : brut;
}
