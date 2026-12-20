import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { KpiCard, StatusPill, SyntheticBanner } from '../components/common/UIPrimitives';
import { resolveApiBaseUrl } from '../services/apiClient';

describe('BloomHealth UI Primitives', () => {
  it('renders KPI card with label, value, and badge', () => {
    render(
      <KpiCard
        label="Operational Beds"
        value="164 / 192"
        subtext="28 available"
        badge="85.4% Occupied"
        badgeTone="warning"
      />
    );
    expect(screen.getByText('Operational Beds')).toBeInTheDocument();
    expect(screen.getByText('164 / 192')).toBeInTheDocument();
    expect(screen.getByText('85.4% Occupied')).toBeInTheDocument();
  });

  it('renders synthetic operational decision-support notice', () => {
    render(<SyntheticBanner />);
    expect(screen.getByText(/Operational Decision Support Only/i)).toBeInTheDocument();
    expect(screen.getByText('Synthetic Demo')).toBeInTheDocument();
  });

  it('renders StatusPill labels accurately', () => {
    render(<StatusPill label="Critical" tone="negative" />);
    expect(screen.getByText('Critical')).toBeInTheDocument();
  });

  it('normalizes VITE_API_URL across local and Render origins', () => {
    expect(resolveApiBaseUrl(undefined)).toBe('/api');
    expect(resolveApiBaseUrl('')).toBe('/api');
    expect(resolveApiBaseUrl('https://bloomhealth-api.onrender.com')).toBe(
      'https://bloomhealth-api.onrender.com/api'
    );
    expect(resolveApiBaseUrl('https://bloomhealth-api.onrender.com/')).toBe(
      'https://bloomhealth-api.onrender.com/api'
    );
    expect(resolveApiBaseUrl('https://bloomhealth-api.onrender.com/api/')).toBe(
      'https://bloomhealth-api.onrender.com/api'
    );
  });
});
