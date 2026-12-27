import { Routes } from '@angular/router';

import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  { path: '', loadComponent: () => import('./pages/login/login').then((m) => m.LoginPage) },
  { path: 'status', loadComponent: () => import('./pages/status/status').then((m) => m.StatusPage) },
  // Page publique d'un membre : visible sans connexion, lien partagé depuis /profil sur Discord
  // Espace membre : mon profil sur chaque serveur, et la liste des membres
  { path: 'me', canActivate: [authGuard], loadComponent: () => import('./pages/me/me').then((m) => m.MePage) },
  {
    path: 'members/:guildId',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/members/members').then((m) => m.MembersPage),
  },
  // Infos du serveur pour ses membres (cartes, gacha, boutique, niveaux, dieux) ; /best : ancienne adresse des cartes
  { path: 'info', canActivate: [authGuard], loadComponent: () => import('./pages/info/pick').then((m) => m.InfoPickPage) },
  { path: 'info/:guildId', canActivate: [authGuard], loadComponent: () => import('./pages/info/info').then((m) => m.InfoPage) },
  { path: 'best', redirectTo: 'info' },
  { path: 'best/:guildId', redirectTo: ({ params }) => `/info/${params['guildId']}?tab=cards` },
  {
    path: 'market/:guildId',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/market/market').then((m) => m.MarketPage),
  },
  { path: 'u/:guildId/:userId', loadComponent: () => import('./pages/member/member').then((m) => m.MemberPage) },
  {
    path: 'servers',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/servers/servers').then((m) => m.ServersPage),
  },
  {
    path: 'dashboard',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/dashboard/dashboard').then((m) => m.DashboardPage),
  },
  {
    path: 'servers/:id',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/server/shell').then((m) => m.ServerShell),
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'general' },
      { path: 'general', loadComponent: () => import('./pages/server/general/general').then((m) => m.GeneralTab) },
      { path: 'xp', loadComponent: () => import('./pages/server/xp/xp').then((m) => m.XpTab) },
      { path: 'welcome', loadComponent: () => import('./pages/server/welcome/welcome').then((m) => m.WelcomeTab) },
      { path: 'roles', loadComponent: () => import('./pages/server/roles/roles').then((m) => m.RolesTab) },
      { path: 'commands', loadComponent: () => import('./pages/server/commands/commands').then((m) => m.CommandsTab) },
      { path: 'stats', loadComponent: () => import('./pages/server/stats/stats').then((m) => m.StatsTab) },
      { path: 'gacha', loadComponent: () => import('./pages/server/gacha/gacha').then((m) => m.GachaTab) },
      { path: 'draft', loadComponent: () => import('./pages/server/draft/draft').then((m) => m.DraftTab) },
      { path: 'krosmoz', loadComponent: () => import('./pages/server/krosmoz/krosmoz').then((m) => m.KrosmozTab) },
      { path: 'quests', loadComponent: () => import('./pages/server/quests/quests').then((m) => m.QuestsTab) },
      { path: 'economy', loadComponent: () => import('./pages/server/economy/economy').then((m) => m.EconomyTab) },
      { path: 'music', loadComponent: () => import('./pages/server/music/music').then((m) => m.MusicTab) },
      { path: 'content', loadComponent: () => import('./pages/server/content/content').then((m) => m.ContentTab) },
      { path: 'history', loadComponent: () => import('./pages/server/history/history').then((m) => m.HistoryTab) },
      { path: 'resets', loadComponent: () => import('./pages/server/resets/resets').then((m) => m.ResetsTab) },
    ],
  },
  { path: '**', redirectTo: '' },
];
