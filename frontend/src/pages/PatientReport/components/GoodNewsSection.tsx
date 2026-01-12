import React, { useState } from 'react';

interface GoodNewsSectionProps {
  items: string[];
}

const GoodNewsSection: React.FC<GoodNewsSectionProps> = ({ items }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  // Show first 4 items by default, rest are expandable
  const visibleItems = isExpanded ? items : items.slice(0, 4);
  const hiddenCount = items.length - 4;

  if (items.length === 0) {
    return null;
  }

  return (
    <div className="good-news">
      <header className="good-news__header">
        <div className="good-news__icon">✓</div>
        <div className="good-news__title-group">
          <h2 className="good-news__title">Celebrating Your Health</h2>
          <p className="good-news__subtitle">
            {items.length} area{items.length !== 1 ? 's' : ''} showing healthy results
          </p>
        </div>
      </header>

      <ul className="good-news__list">
        {visibleItems.map((item, index) => (
          <li key={index} className="good-news__item">
            <span className="good-news__item-icon">✓</span>
            <span className="good-news__item-text">{item}</span>
          </li>
        ))}
      </ul>

      {hiddenCount > 0 && (
        <button
          className="good-news__toggle"
          onClick={() => setIsExpanded(!isExpanded)}
          aria-expanded={isExpanded}
        >
          {isExpanded ? (
            <>Show less</>
          ) : (
            <>+{hiddenCount} more healthy finding{hiddenCount !== 1 ? 's' : ''}</>
          )}
        </button>
      )}

      <p className="good-news__message">
        These results indicate your body is functioning well in these areas.
        Keep up the good work with your healthy lifestyle choices.
      </p>
    </div>
  );
};

export default GoodNewsSection;
