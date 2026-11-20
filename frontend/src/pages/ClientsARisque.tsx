import { useState } from 'react';
import { api } from '../lib/api';
import { useAsync } from '../hooks/useAsync';
import { Alert } from '../components/ui/Alert';
import { Badge } from '../components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Chargement } from '../components/ui/Chargement';
import { EmptyState } from '../components/ui/EmptyState';
import { Input } from '../components/ui/Input';
import { Pagination } from '../components/ui/Pagination';
import { Select } from '../components/ui/Select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
} from '../components/ui/Table';
import { ORDER_BY_LABELS, RISK_LABELS, label, varianteRisque } from '../lib/labels';
import { formatDateHeure, formatPourcentage, formatTexte, NON_DISPONIBLE } from '../lib/format';
import type { OrderBy } from '../types';

const OPTIONS_NIVEAU = [
  { value: 'HIGH', label: 'Risque élevé' },
  { value: 'MEDIUM', label: 'Risque moyen' },
  { value: 'LOW', label: 'Risque faible' },
];

const OPTIONS_TRI: { value: OrderBy; label: string }[] = [
  { value: 'fusion_desc', label: ORDER_BY_LABELS.fusion_desc },
  { value: 'fusion_asc', label: ORDER_BY_LABELS.fusion_asc },
  { value: 'ml_desc', label: ORDER_BY_LABELS.ml_desc },
  { value: 'dl_desc', label: ORDER_BY_LABELS.dl_desc },
  { value: 'recent', label: ORDER_BY_LABELS.recent },
];

/** Liste des clients présentant le plus grand risque de désabonnement. */
export function ClientsARisque() {
  const [page, setPage] = useState(1);
  const [filtreNiveau, setFiltreNiveau] = useState('');
  const [recherche, setRecherche] = useState('');
  const [tri, setTri] = useState<OrderBy>('fusion_desc');

  const donneesAsync = useAsync(
    () =>
      api.listRiskCustomers({
        page,
        page_size: 20,
        risk_level: filtreNiveau || undefined,
        search: recherche.trim() || undefined,
        order_by: tri,
      }),
    [page, filtreNiveau, recherche, tri],
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Clients à risque</CardTitle>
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
            label="Recherche (identifiant ou nom)"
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

        {donneesAsync.chargement && <Chargement />}
        {donneesAsync.erreur && (
          <Alert variant="error" title="Chargement impossible">
            {donneesAsync.erreur}
          </Alert>
        )}
        {!donneesAsync.chargement &&
          !donneesAsync.erreur &&
          donneesAsync.donnees?.items.length === 0 && (
            <EmptyState
              titre="Aucun client à risque"
              description="Aucune prédiction ne correspond aux filtres sélectionnés."
            />
          )}

        {donneesAsync.donnees && donneesAsync.donnees.items.length > 0 && (
          <>
            <Table>
              <TableHead>
                <TableRow>
                  <TableHeaderCell>Client</TableHeaderCell>
                  <TableHeaderCell>Nom</TableHeaderCell>
                  <TableHeaderCell>Score fusion</TableHeaderCell>
                  <TableHeaderCell>Score ML</TableHeaderCell>
                  <TableHeaderCell>Score DL</TableHeaderCell>
                  <TableHeaderCell>Niveau</TableHeaderCell>
                  <TableHeaderCell>Version</TableHeaderCell>
                  <TableHeaderCell>Date</TableHeaderCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {donneesAsync.donnees.items.map((ligne) => (
                  <TableRow key={ligne.prediction_id}>
                    <TableCell className="font-medium text-slate-800">{ligne.customer_id}</TableCell>
                    <TableCell>{ligne.full_name ?? NON_DISPONIBLE}</TableCell>
                    <TableCell>{formatPourcentage(ligne.fusion_probability)}</TableCell>
                    <TableCell>{formatPourcentage(ligne.ml_probability)}</TableCell>
                    <TableCell>{formatPourcentage(ligne.dl_probability)}</TableCell>
                    <TableCell>
                      <Badge variant={varianteRisque(ligne.risk_level)}>
                        {label(RISK_LABELS, ligne.risk_level)}
                      </Badge>
                    </TableCell>
                    <TableCell>{formatTexte(ligne.model_version)}</TableCell>
                    <TableCell>{formatDateHeure(ligne.created_at)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <Pagination meta={donneesAsync.donnees.meta} onChange={setPage} />
          </>
        )}
      </CardContent>
    </Card>
  );
}
