import React, { lazy, Suspense, useState } from 'react';
import { Camera, UserPlus } from '@phosphor-icons/react';
import { useTranslation } from 'react-i18next';

import { parsePlayerInput } from '../../utils/playerUtils';
import { useAnalytics } from '../../hooks/useAnalytics';

const ImageUploadModal = lazy(() => import('../modals/ImageUploadModal'));

interface ManualPlayerEntryProps {
  onPlayersAdded: (players: string[]) => void;
}

const ManualPlayerEntry: React.FC<ManualPlayerEntryProps> = ({ onPlayersAdded }) => {
  const { t } = useTranslation();
  const { trackPlayerAction } = useAnalytics();
  const [playerInput, setPlayerInput] = useState('');
  const [isImageModalOpen, setIsImageModalOpen] = useState(false);

  const { names, separator } = parsePlayerInput(playerInput);
  const playerCount = names.length;
  const isMultiInput = separator !== null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    e.stopPropagation();

    if (names.length === 0) return;

    const method = names.length > 1 ? 'manual-bulk' : 'manual-single';
    trackPlayerAction('add_players', { method, count: names.length });
    onPlayersAdded(names);
    setPlayerInput('');
  };

  const handleImagePlayersAdded = (players: string[]) => {
    onPlayersAdded(players);
  };

  return (
    <div className="player-entry-container">
      <form onSubmit={handleSubmit} className="player-entry-form">
        <div className="player-input-wrapper">
          <input
            type="text"
            value={playerInput}
            onChange={(e) => setPlayerInput(e.target.value)}
            placeholder={t('players.entry.placeholder')}
            className="player-entry-input"
            data-testid="player-entry-input"
            autoComplete="off"
            autoCapitalize="words"
            autoCorrect="off"
            spellCheck="false"
          />
        </div>
        <div className="player-entry-actions">
          <button
            type="button"
            className="camera-button"
            onClick={() => setIsImageModalOpen(true)}
            title={t('players.entry.importImage')}
            aria-label={t('players.entry.importImage')}
            data-testid="open-image-modal-button"
          >
            <Camera size={20} weight="bold" />
          </button>
          <button
            type="submit"
            className="add-player-button"
            disabled={!playerInput.trim()}
            data-testid="add-player-button"
          >
            <UserPlus size={18} weight="bold" />
            {isMultiInput && playerCount > 1
              ? t('players.entry.addMultiple', { count: playerCount })
              : t('players.entry.addSingle')}
          </button>
        </div>
      </form>

      {isMultiInput && playerCount > 1 && (
        <p className="multi-input-hint">
          {t('players.entry.detectedHint', { count: playerCount, separator })}
        </p>
      )}

      {isImageModalOpen && (
        <Suspense fallback={null}>
          <ImageUploadModal
            isOpen
            onClose={() => setIsImageModalOpen(false)}
            onPlayersAdded={handleImagePlayersAdded}
          />
        </Suspense>
      )}
    </div>
  );
};

export default ManualPlayerEntry;
