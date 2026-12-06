import React, { useState, useEffect, useId } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { ErrorBanner } from '../common/ErrorBanner';
import { useStudio } from '../../context/StudioContext';

interface CreateProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const CreateProjectModal: React.FC<CreateProjectModalProps> = ({ isOpen, onClose }) => {
  const { createProject, setView } = useStudio();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [touched, setTouched] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const nameId = useId();
  const descId = useId();
  const nameErrorId = useId();

  useEffect(() => {
    if (isOpen) {
      setName('');
      setDescription('');
      setTouched(false);
      setSubmitError(null);
    }
  }, [isOpen]);

  const trimmedName = name.trim();
  const validationError =
    touched && trimmedName.length === 0
      ? 'Project name is required.'
      : trimmedName.length > 100
      ? 'Project name must be 100 characters or fewer.'
      : null;

  const isValid = trimmedName.length > 0 && trimmedName.length <= 100;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setTouched(true);
    setSubmitError(null);
    if (!isValid || isSubmitting) return;

    try {
      setIsSubmitting(true);
      await createProject(trimmedName, description.trim());
      onClose();
      setView('importer');
    } catch (err: any) {
      setSubmitError(err?.message || 'Failed to create project.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="New project"
      description="Create a workspace for a 2D tileset, map layout, and 3D reconstruction."
      maxWidth="sm"
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {submitError && <ErrorBanner title="Creation failed" message={submitError} />}

        <div className="space-y-1.5">
          <label htmlFor={nameId} className="block text-[13px] font-medium text-[#E9E6DF]">
            Project name <span className="text-[#E07A70]" aria-hidden="true">*</span>
          </label>
          <input
            id={nameId}
            type="text"
            required
            maxLength={101}
            placeholder="e.g. Stone Crypt Level 01"
            value={name}
            onChange={(e) => setName(e.target.value)}
            onBlur={() => setTouched(true)}
            aria-invalid={Boolean(validationError)}
            aria-describedby={validationError ? nameErrorId : undefined}
            className="w-full bg-[#171918] border border-[#4A504C] rounded px-3 py-2 text-[13px] text-[#E9E6DF] placeholder-[#848078] focus:border-[#D6A76A] focus:outline-none"
          />
          {validationError && (
            <p id={nameErrorId} role="alert" className="text-xs text-[#E07A70]">
              {validationError}
            </p>
          )}
        </div>

        <div className="space-y-1.5">
          <label htmlFor={descId} className="block text-[13px] font-medium text-[#E9E6DF]">
            Description <span className="text-xs text-[#A8A49B] font-normal">(optional)</span>
          </label>
          <textarea
            id={descId}
            rows={3}
            placeholder="Notes on tileset source, map dimensions, or reconstruction goals..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full bg-[#171918] border border-[#4A504C] rounded px-3 py-2 text-[13px] text-[#E9E6DF] placeholder-[#848078] focus:border-[#D6A76A] focus:outline-none resize-none"
          />
        </div>

        <div className="flex items-center justify-end gap-2 pt-3 border-t border-[#323633]">
          <Button type="button" variant="ghost" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" disabled={!isValid || isSubmitting} isLoading={isSubmitting}>
            Create project
          </Button>
        </div>
      </form>
    </Modal>
  );
};
