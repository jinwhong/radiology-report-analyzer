import React from 'react';
import { CenterBrandingConfig } from '../PatientReport';

interface CenterBrandingProps {
  config: CenterBrandingConfig;
}

const CenterBranding: React.FC<CenterBrandingProps> = ({ config }) => {
  return (
    <div className="center-branding">
      {config.logoUrl ? (
        <img
          src={config.logoUrl}
          alt={`${config.centerName} logo`}
          className="center-branding__logo"
        />
      ) : (
        <div className="center-branding__placeholder">
          <span className="center-branding__placeholder-icon">+</span>
        </div>
      )}
      <div className="center-branding__info">
        <h1 className="center-branding__name">{config.centerName}</h1>
        {config.contactInfo && (
          <p className="center-branding__contact">{config.contactInfo}</p>
        )}
      </div>
    </div>
  );
};

export default CenterBranding;
