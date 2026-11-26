import React, { useState } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { useStudio } from '../../context/StudioContext';
import { Shield, Sparkles, MapPin, Grid, Layers } from 'lucide-react';

interface CreateProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const CreateProjectModal: React.FC<CreateProjectModalProps> = ({ isOpen, onClose }) => {
  const { createProject, setView } = useStudio();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [preset, setPreset] = useState<'dungeon' | 'overworld' | 'platformer'>('dungeon');
  const [tileSize, setTileSize] = useState<number>(16);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const presets = [
    {
      id: 'dungeon',
      title: '16x16 Dungeon Crawler',
      desc: 'Stone masonry, flagstone floors, doors, torches, and dungeon chests.',
      icon: <Shield className="w-4 h-4 text-sky-400" />,
      defaultTileSize: 16,
    },
    {
      id: 'overworld',
      title: '32x32 Overworld RPG',
      desc: 'Lush grass, dirt paths, water cliffs, vegetation, and village roofs.',
      icon: <MapPin className="w-4 h-4 text-purple-400" />,
      defaultTileSize: 32,
    },
    {
      id: 'platformer',
      title: '8x8 Arcade Micro-Retro',
      desc: 'High-contrast arcade platforms, hazard spikes, and modular staircases.',
      icon: <Grid className="w-4 h-4 text-emerald-400" />,
      defaultTileSize: 8,
    },
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;

    try {
      setIsSubmitting(true);
      await createProject(name.trim(), description.trim());
      onClose();
      setView('importer');
    } catch {
      // Handled by StudioContext toast
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Create New RetroForge Project"
      description="Initialize a 3D level workspace with preset dimensional rules."
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Project Name <span className="text-rose-400">*</span>
          </label>
          <input
            type="text"
            required
            placeholder="e.g., Catacomb Level 01"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3.5 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Description (Optional)
          </label>
          <textarea
            rows={2}
            placeholder="Brief notes on level style and target visual aesthetic..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors resize-none"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-2">
            Environment Archetype Preset
          </label>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
            {presets.map((p) => {
              const isSelected = preset === p.id;
              return (
                <div
                  key={p.id}
                  onClick={() => {
                    setPreset(p.id as any);
                    setTileSize(p.defaultTileSize);
                  }}
                  className={`p-3 rounded-xl border cursor-pointer transition-all ${
                    isSelected
                      ? 'bg-sky-500/10 border-sky-500/50 shadow-md'
                      : 'bg-slate-950/60 border-slate-800/80 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center space-x-2 mb-1.5">
                    {p.icon}
                    <span className="text-xs font-semibold text-slate-200">{p.title}</span>
                  </div>
                  <p className="text-[10px] text-slate-400 leading-snug">{p.desc}</p>
                </div>
              );
            })}
          </div>
        </div>

        <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800/80 text-xs text-slate-400">
          <span>Grid Cell Dimension:</span>
          <span className="font-mono text-sky-400 font-bold">{tileSize}x{tileSize} px</span>
        </div>

        <div className="flex items-center justify-end space-x-2 pt-2 border-t border-slate-800">
          <Button type="button" variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" isLoading={isSubmitting}>
            Create Project & Import Assets
          </Button>
        </div>
      </form>
    </Modal>
  );
};
