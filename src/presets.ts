export interface Orbit {
  axis: number;
  period: number;
  epoch: number;
  impact: number;
  radius: number;
}

export interface Preset {
  id: string;
  name: string;
  min: number;
  max: number;
  defaultTime: number;
  crossingTime: number;
  clearTime: number;
  planets: readonly [{ name: string; pattern: 'stripes'; orbit: Orbit }, { name: string; pattern: 'dots'; orbit: Orbit }];
}

export const presets: readonly [Preset, Preset] = [
  {
    id: 'ember-reach', name: 'Ember Reach', min: -6, max: 6, defaultTime: 0, crossingTime: 0, clearTime: 3,
    planets: [
      { name: 'Luma', pattern: 'stripes', orbit: { axis: 3, period: 12, epoch: 0, impact: 0.12, radius: 0.22 } },
      { name: 'Neri', pattern: 'dots', orbit: { axis: 4, period: 18, epoch: 0.2, impact: 0.20, radius: 0.15 } }
    ]
  },
  {
    id: 'veil-harbor', name: 'Veil Harbor', min: 0, max: 24, defaultTime: 6, crossingTime: 6, clearTime: 10,
    planets: [
      { name: 'Tavi', pattern: 'stripes', orbit: { axis: 3.5, period: 16, epoch: 6, impact: -0.25, radius: 0.18 } },
      { name: 'Oren', pattern: 'dots', orbit: { axis: 4.3, period: 24, epoch: 6.2, impact: 0.35, radius: 0.24 } }
    ]
  }
];
