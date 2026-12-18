import { useState } from 'react';
import { ImagePlus, Trash2, Star, Upload } from 'lucide-react';
import { pmsApi, mediaApi } from '../../api/index.js';

const MAX_PHOTOS = 12;
/** The image link as a normalized https URL, or null — only these are stored or rendered. */
const safeHttpsUrl = (u) => {
  try {
    const url = new URL(String(u).trim());
    if (url.protocol !== 'https:' || url.username || url.password) return null;
    return /^https:\/\/[^\s"'<>]+$/.test(url.href) ? url.href : null;
  } catch { return null; }
};

/** Guest-facing photos for one room type, shown on the public booking page. The first
 *  photo is the cover. Hotels can upload a photo or paste an https image link. */
export default function RoomTypePhotos({ roomType, onSaved }) {
  const [photos, setPhotos] = useState(() => (roomType.photoUrls || []).map(safeHttpsUrl).filter(Boolean));
  const [link, setLink] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const save = async (next) => {
    setBusy(true); setError('');
    try {
      const res = await pmsApi.updateRoomType(roomType.id, {
        name: roomType.name, description: roomType.description, maxOccupancy: roomType.maxOccupancy, photoUrls: next,
      });
      setPhotos((res.data.data?.photoUrls || next).map(safeHttpsUrl).filter(Boolean));
      onSaved?.();
    } catch (err) {
      setError(err?.response?.data?.message || 'Could not save photos');
    } finally { setBusy(false); }
  };

  const addLink = (e) => {
    e.preventDefault();
    const url = safeHttpsUrl(link);
    if (!url) { setError('Paste an https:// image link'); return; }
    if (photos.includes(url)) { setLink(''); return; }
    setLink('');
    save([...photos, url]);
  };

  const upload = async (e) => {
    const files = [...(e.target.files || [])].slice(0, MAX_PHOTOS - photos.length);
    e.target.value = '';
    if (!files.length) return;
    setBusy(true); setError('');
    const added = [];
    for (const f of files) {
      try { const res = await mediaApi.upload(f, 'room-photos', 'image'); const url = safeHttpsUrl(res.data.data?.url); if (url) added.push(url); }
      catch (err) { setError(err?.response?.data?.message || 'Upload failed. You can paste an image link instead.'); }
    }
    setBusy(false);
    if (added.length) save([...photos, ...added]);
  };

  const remove = (url) => save(photos.filter((p) => p !== url));
  const makeCover = (url) => save([url, ...photos.filter((p) => p !== url)]);
  const full = photos.length >= MAX_PHOTOS;

  return (
    <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--gray-100)' }}>
      <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 8 }}>
        Photos <span style={{ fontWeight: 400, color: 'var(--gray-500)' }}>· shown to guests on your booking page; the first is the cover ({photos.length}/{MAX_PHOTOS})</span>
      </div>
      {photos.length > 0 && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 10 }}>
          {photos.map((url, i) => (
            <div key={url} style={{ position: 'relative', width: 112, height: 80, borderRadius: 8, overflow: 'hidden', border: i === 0 ? '2px solid var(--green)' : '1px solid var(--gray-200)' }}>
              <img src={safeHttpsUrl(url) || undefined} alt={`${roomType.name} photo ${i + 1}`} referrerPolicy="no-referrer" style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
              {i === 0 && <span style={{ position: 'absolute', left: 4, top: 4, background: 'var(--green)', color: '#fff', fontSize: 10, fontWeight: 700, padding: '1px 6px', borderRadius: 999 }}>Cover</span>}
              <div style={{ position: 'absolute', right: 4, bottom: 4, display: 'flex', gap: 4 }}>
                {i > 0 && <button type="button" title="Make cover" aria-label="Make cover photo" disabled={busy} onClick={() => makeCover(url)} style={photoBtn}><Star size={12} /></button>}
                <button type="button" title="Remove photo" aria-label="Remove photo" disabled={busy} onClick={() => remove(url)} style={photoBtn}><Trash2 size={12} /></button>
              </div>
            </div>
          ))}
        </div>
      )}
      {!full && (
        <form onSubmit={addLink} style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
          <label className="admin-row-btn" style={{ ...btn, cursor: busy ? 'default' : 'pointer' }}>
            <Upload size={14} /> Upload photos
            <input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden disabled={busy} onChange={upload} />
          </label>
          <input value={link} onChange={(e) => setLink(e.target.value)} placeholder="or paste an https:// image link" style={{ height: 34, padding: '0 10px', borderRadius: 8, border: '1px solid var(--gray-200)', fontSize: 13, flex: 1, minWidth: 220 }} />
          <button type="submit" className="admin-row-btn" style={btn} disabled={busy || !link.trim()}><ImagePlus size={14} /> Add link</button>
          {busy && <span style={{ fontSize: 12, color: 'var(--gray-500)' }}>Saving…</span>}
        </form>
      )}
      {error && <div style={{ color: '#B91C1C', fontSize: 12.5, marginTop: 6 }}>{error}</div>}
    </div>
  );
}

const btn = { width: 'auto', height: 34, padding: '0 12px', display: 'inline-flex', alignItems: 'center', gap: 6 };
const photoBtn = { width: 22, height: 22, borderRadius: 6, border: 0, background: '#ffffffe6', display: 'grid', placeItems: 'center', cursor: 'pointer', padding: 0 };
