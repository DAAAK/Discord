import { Routes } from '@angular/router';

import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  { path: '', loadComponent: () => import('./pages/login/login').then((m) => m.LoginPage) },
  {
    path: 'leaderboard/:id',
    loadComponent: () => import('./pages/leaderboard/leaderboard').then((m) => m.PublicLeaderboardPage),
  },
  { path: 'status', loadComponent: () => import('./pages/status/status').then((m) => m.StatusPage) },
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
      { path: 'music', loadComponent: () => import('./pages/server/music/music').then((m) => m.MusicTab) },
      { path: 'content', loadComponent: () => import('./pages/server/content/content').then((m) => m.ContentTab) },
      { path: 'history', loadComponent: () => import('./pages/server/history/history').then((m) => m.HistoryTab) },
    ],
  },
  { path: '**', redirectTo: '' },
];
