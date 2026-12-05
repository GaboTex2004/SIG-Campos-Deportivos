import { useEffect, useRef } from 'react';
import { Search, X } from 'lucide-react';

export default function SearchBar({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const typing =
        target instanceof HTMLElement &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT' ||
          target.isContentEditable);

      const isSlash = event.key === '/' && !typing;
      const isSpotlight =
        (event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k';

      if (isSlash || isSpotlight) {
        event.preventDefault();
        inputRef.current?.focus();
        inputRef.current?.select();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <div className="spotlight">
      <Search size={15} className="spotlight__icon" aria-hidden="true" />
      <label htmlFor="map-search" className="sr-only">
        Buscar instalación
      </label>
      <input
        id="map-search"
        ref={inputRef}
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Buscar cancha, deporte o código OSM"
        autoComplete="off"
        spellCheck={false}
      />
      {value ? (
        <button
          type="button"
          className="spotlight__clear"
          onClick={() => {
            onChange('');
            inputRef.current?.focus();
          }}
          aria-label="Limpiar búsqueda"
        >
          <X size={13} />
        </button>
      ) : (
        <kbd className="spotlight__hint" aria-hidden="true">
          /
        </kbd>
      )}
    </div>
  );
}
