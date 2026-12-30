import { Routes } from '@angular/router';
import { CortesComponent } from './paginas/cortes/cortes.component';
import { EncargosComponent } from './paginas/encargos/encargos.component';
import { FaturasComponent } from './paginas/faturas/faturas.component';
import { PagamentosComponent } from './paginas/pagamentos/pagamentos.component';
import { TarifasComponent } from './paginas/tarifas/tarifas.component';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'faturas' },
  { path: 'faturas', component: FaturasComponent, title: 'Leituras e faturas' },
  { path: 'tarifas', component: TarifasComponent, title: 'Tarifas' },
  { path: 'encargos', component: EncargosComponent, title: 'Encargos' },
  { path: 'cortes', component: CortesComponent, title: 'Cortes' },
  { path: 'pagamentos', component: PagamentosComponent, title: 'Pagamentos' },
  { path: '**', redirectTo: 'faturas' },
];
