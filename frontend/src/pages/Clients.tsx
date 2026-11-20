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
import { Textarea } from '../components/ui/Textarea';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from '../components/ui/Table';
import { TEXT_TYPE_LABELS, label } from '../lib/labels';
import {
  formatBooleen,
  formatDateHeure,
  formatEntier,
  formatNombre,
  formatTexte,
  NON_DISPONIBLE,
} from '../lib/format';
import type { Customer, CustomerText, TextType } from '../types';

const OPTIONS_TYPE_TEXTE = [
  { value: 'REVIEW', label: 'Avis' },
  { value: 'COMPLAINT', label: 'Réclamation' },
  { value: 'SUPPORT_TICKET', label: 'Ticket de support' },
];

/** Consultation des clients : liste, détail et ajout de textes. */
export function Clients() {
  const [page, setPage] = useState(1);
  const [recherche, setRecherche] = useState('');
  const [avecTextes, setAvecTextes] = useState(false);

  const clientsAsync = useAsync(
    () =>
      api.listCustomers({
        page,
        page_size: 20,
        search: recherche.trim() || undefined,
        with_texts_only: avecTextes || undefined,
      }),
    [page, recherche, avecTextes],
  );

  const [detail, setDetail] = useState<Customer | null>(null);
  const [detailErreur, setDetailErreur] = useState<string | null>(null);

  const ouvrirDetail = (client: Customer) => {
    setDetailErreur(null);
    setDetail(client);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Clients</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2">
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
          <label className="flex items-end gap-2 pb-2 text-sm text-slate-600">
            <input
              type="checkbox"
              checked={avecTextes}
              onChange={(event) => {
                setAvecTextes(event.target.checked);
                setPage(1);
              }}
              className="h-4 w-4 rounded border-slate-300"
            />
            Afficher uniquement les clients ayant des textes
          </label>
        </div>

        {clientsAsync.chargement && <Chargement />}
        {clientsAsync.erreur && (
          <Alert variant="error" title="Chargement impossible">
            {clientsAsync.erreur}
          </Alert>
        )}
        {!clientsAsync.chargement &&
          !clientsAsync.erreur &&
          clientsAsync.donnees?.items.length === 0 && (
            <EmptyState
              titre="Aucun client"
              description="Aucun client ne correspond aux filtres sélectionnés."
            />
          )}

        {clientsAsync.donnees && clientsAsync.donnees.items.length > 0 && (
          <>
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Client</TableHeaderCell>
                  <TableHeaderCell>Âge</TableHeaderCell>
                  <TableHeaderCell>Ancienneté</TableHeaderCell>
                  <TableHeaderCell>Facture mensuelle</TableHeaderCell>
                  <TableHeaderCell>Contrat</TableHeaderCell>
                  <TableHeaderCell>Étiquette désabonnement</TableHeaderCell>
                  <TableHeaderCell>Actions</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {clientsAsync.donnees.items.map((client) => (
                  <TableRow key={client.id}>
                    <TableCell className="font-medium text-slate-800">{client.customer_id}</TableCell>
                    <TableCell>{formatEntier(client.age)}</TableCell>
                    <TableCell>{formatEntier(client.tenure)}</TableCell>
                    <TableCell>{formatNombre(client.monthly_charges, 2)}</TableCell>
                    <TableCell>{formatTexte(client.contract_type)}</TableCell>
                    <TableCell>
                      <Badge variant={client.churn_label ? 'danger' : 'neutral'}>
                        {formatBooleen(client.churn_label)}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Button size="sm" variant="outline" onClick={() => ouvrirDetail(client)}>
                        Consulter
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <Pagination meta={clientsAsync.donnees.meta} onChange={setPage} />
          </>
        )}
      </CardContent>

      <Dialog
        open={detail !== null}
        onClose={() => {
          setDetail(null);
          setDetailErreur(null);
        }}
        title={detail ? `Client ${detail.customer_id}` : 'Détail du client'}
      >
        {detailErreur && <Alert variant="error">{detailErreur}</Alert>}
        {detail && (
          <FicheClient client={detail} onErreur={setDetailErreur} />
        )}
      </Dialog>
    </Card>
  );
}

function FicheClient({ client, onErreur }: { client: Customer; onErreur: (message: string) => void }) {
  const textesAsync = useAsync(() => api.listCustomerTexts(client.customer_id), [client.customer_id]);
  const [type, setType] = useState<TextType>('REVIEW');
  const [contenu, setContenu] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [erreurTexte, setErreurTexte] = useState<string | null>(null);
  const [succes, setSucces] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setErreurTexte(null);
    setSucces(null);
    if (contenu.trim().length < 3) {
      setErreurTexte('Le texte doit comporter au moins 3 caractères.');
      return;
    }
    setEnvoi(true);
    try {
      await api.addCustomerText(client.customer_id, {
        text_content: contenu.trim(),
        text_type: type,
      });
      setContenu('');
      setSucces('Texte ajouté avec succès.');
      textesAsync.recharger();
    } catch (error: unknown) {
      const message = messageErreur(error);
      setErreurTexte(message);
      onErreur(message);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <div className="space-y-5 text-sm">
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <InfoLigne label="Âge" valeur={formatEntier(client.age)} />
        <InfoLigne label="Genre" valeur={formatTexte(client.gender)} />
        <InfoLigne label="Ancienneté (mois)" valeur={formatEntier(client.tenure)} />
        <InfoLigne label="Facture mensuelle" valeur={formatNombre(client.monthly_charges, 2)} />
        <InfoLigne label="Facture totale" valeur={formatNombre(client.total_charges, 2)} />
        <InfoLigne label="Contrat" valeur={formatTexte(client.contract_type)} />
        <InfoLigne label="Paiement" valeur={formatTexte(client.payment_method)} />
        <InfoLigne label="Internet" valeur={formatTexte(client.internet_service)} />
        <InfoLigne label="Réclamations" valeur={formatEntier(client.number_of_complaints)} />
        <InfoLigne label="Étiquette désabonnement" valeur={formatBooleen(client.churn_label)} />
        <InfoLigne label="Compte lié" valeur={client.user_id === null ? NON_DISPONIBLE : String(client.user_id)} />
        <InfoLigne label="Créé le" valeur={formatDateHeure(client.created_at)} />
      </dl>

      <div>
        <p className="mb-2 font-medium text-slate-700">Textes du client</p>
        {textesAsync.chargement && <Chargement hauteur="h-24" />}
        {textesAsync.erreur && <Alert variant="error">{textesAsync.erreur}</Alert>}
        {!textesAsync.chargement &&
          !textesAsync.erreur &&
          textesAsync.donnees?.length === 0 && (
            <EmptyState titre="Aucun texte" description="Ce client n'a encore aucun retour enregistré." />
          )}
        {textesAsync.donnees && textesAsync.donnees.length > 0 && (
          <ul className="space-y-2">
            {textesAsync.donnees.map((texte: CustomerText) => (
              <li key={texte.id} className="rounded-md border border-slate-200 px-3 py-2">
                <div className="mb-1 flex items-center justify-between">
                  <Badge variant="brand">{label(TEXT_TYPE_LABELS, texte.text_type)}</Badge>
                  <span className="text-xs text-slate-400">{formatDateHeure(texte.created_at)}</span>
                </div>
                <p className="whitespace-pre-line text-slate-700">{texte.text_content}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

      <form onSubmit={onSubmit} className="space-y-3 border-t border-slate-100 pt-4">
        <p className="font-medium text-slate-700">Ajouter un texte</p>
        {erreurTexte && <Alert variant="error">{erreurTexte}</Alert>}
        {succes && <Alert variant="success">{succes}</Alert>}
        <Select
          label="Type de texte"
          name="text_type"
          options={OPTIONS_TYPE_TEXTE}
          value={type}
          onChange={(event) => setType(event.target.value as TextType)}
        />
        <Textarea
          label="Contenu"
          name="text_content"
          rows={3}
          value={contenu}
          onChange={(event) => setContenu(event.target.value)}
          placeholder="Saisissez le texte du client…"
        />
        <Button type="submit" loading={envoi} disabled={envoi}>
          Ajouter
        </Button>
      </form>
    </div>
  );
}
