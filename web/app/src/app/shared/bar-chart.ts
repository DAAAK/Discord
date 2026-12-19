import { Component, computed, input } from '@angular/core';

export interface ChartSeries {
  label: string;
  color: string;
  values: number[];
}

const HEIGHT = 160;
const WIDTH = 960; // repère du SVG ; il est ensuite étiré à la largeur du panneau

/**
 * Graphique en barres simple (SVG, sans bibliothèque) : une ou plusieurs séries côte à côte.
 * Survoler une barre affiche sa valeur exacte.
 */
@Component({
  selector: 'app-bar-chart',
  template: `
    <div class="chart">
      @if (series().length > 1) {
        <div class="legend">
          @for (s of series(); track s.label) {
            <span><i [style.background]="s.color"></i>{{ s.label }}</span>
          }
        </div>
      }
      <svg [attr.viewBox]="'0 0 ' + width + ' ' + (height + 22)" role="img">
        <line x1="0" [attr.x2]="width" [attr.y1]="height" [attr.y2]="height" class="axis" />
        @for (bar of bars(); track $index) {
          <rect [attr.x]="bar.x" [attr.y]="height - bar.h" [attr.width]="bar.w" [attr.height]="bar.h" [attr.fill]="bar.color" rx="2">
            <title>{{ bar.title }}</title>
          </rect>
        }
        @for (tick of ticks(); track tick.x) {
          <text [attr.x]="tick.x" [attr.y]="height + 16" text-anchor="middle">{{ tick.label }}</text>
        }
      </svg>
      <div class="max muted">{{ format()(max()) }}</div>
    </div>
  `,
  styles: `
    .chart { position: relative; }
    svg { width: 100%; height: auto; display: block; }
    .axis { stroke: var(--border); }
    text { fill: var(--muted); font-size: 11px; }
    .max { position: absolute; top: 0; right: 0; font-size: 12px; }
    .legend { display: flex; gap: 14px; font-size: 13px; margin-bottom: 6px; }
    .legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }
  `,
})
export class BarChart {
  readonly series = input.required<ChartSeries[]>();
  readonly labels = input.required<string[]>();
  /** Affichage d'une valeur (ex. minutes → heures) */
  readonly format = input<(value: number) => string>((value) => value.toLocaleString());
  protected readonly height = HEIGHT;

  protected readonly width = WIDTH;
  private readonly group = computed(() => WIDTH / Math.max(1, this.labels().length));
  protected readonly max = computed(() => Math.max(1, ...this.series().flatMap((s) => s.values)));

  protected readonly bars = computed(() => {
    const count = this.series().length;
    const group = this.group();
    const gap = Math.min(6, group * 0.25);
    const barWidth = (group - gap) / count;

    return this.series().flatMap((s, index) =>
      s.values.map((value, i) => ({
        x: i * group + gap / 2 + index * barWidth,
        w: Math.max(0.5, barWidth - (count > 1 ? 1 : 0)),
        h: Math.round((value / this.max()) * HEIGHT),
        color: s.color,
        title: `${this.labels()[i]} • ${s.label} : ${this.format()(value)}`,
      })),
    );
  });

  /** Une étiquette sur l'axe tous les N groupes, pour qu'elles ne se chevauchent pas. */
  protected readonly ticks = computed(() => {
    const labels = this.labels();
    const every = Math.max(1, Math.ceil(labels.length / 12));
    const group = this.group();

    return labels.map((label, i) => ({ x: Math.min(WIDTH - 24, Math.max(24, i * group + group / 2)), label })).filter((_, i) => i % every === 0);
  });
}
