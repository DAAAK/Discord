import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { ApiService } from './api.service';

/** Pages réservées aux utilisateurs connectés avec Discord. */
export const authGuard: CanActivateFn = async () => {
  const api = inject(ApiService);
  const me = api.me() ?? (await api.loadMe());

  return me ? true : inject(Router).createUrlTree(['/']);
};
