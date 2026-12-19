import { ContentKind } from '../../../core/models';

export interface FieldDef {
  name: string;
  label: string;
  type: 'text' | 'number' | 'select' | 'textarea';
  options?: string[];
  placeholder?: string;
}

export interface KindDef {
  kind: ContentKind;
  label: string;
  module: string;
  hint: string;
  /** Champ qui identifie une ligne (non modifiable une fois créée) */
  key: FieldDef;
  fields: FieldDef[];
}

export const KINDS: KindDef[] = [
  {
    kind: 'gifs',
    label: 'GIFs',
    module: 'gifs',
    hint: 'Utilisables avec /gif <nom>.',
    key: { name: 'name', label: 'Nom', type: 'text', placeholder: 'bonjour' },
    fields: [{ name: 'url', label: 'URL', type: 'text', placeholder: 'https://…' }],
  },
  {
    kind: 'webtoons',
    label: 'Webtoons',
    module: 'webtoons',
    hint: 'La liste publiée dans le salon des webtoons est mise à jour automatiquement.',
    key: { name: 'name', label: 'Nom', type: 'text' },
    fields: [
      { name: 'chapter', label: 'Chapitre', type: 'number' },
      { name: 'status', label: 'Statut', type: 'select', options: ['To Read', 'On Going', 'Up to Date', 'Done'] },
    ],
  },
  {
    kind: 'streamers',
    label: 'Streamers',
    module: 'twitch',
    hint: 'Le bot annonce leurs lives Twitch dans le salon du module Twitch.',
    key: { name: 'userId', label: 'ID Discord du membre', type: 'text', placeholder: '123456789012345678' },
    fields: [{ name: 'twitchUsername', label: 'Pseudo Twitch', type: 'text' }],
  },
  {
    kind: 'help',
    label: "Menu d'aide",
    module: 'help',
    hint: "Entrées affichées dans le menu d'aide (/help).",
    key: { name: 'name', label: 'Commande', type: 'text', placeholder: '/rank' },
    fields: [{ name: 'description', label: 'Description', type: 'textarea' }],
  },
];
