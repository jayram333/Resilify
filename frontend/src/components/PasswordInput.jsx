import React, { useState } from 'react';
import { Lock, Eye, EyeOff } from 'lucide-react';

const PasswordInput = ({
  value,
  onChange,
  name = 'password',
  placeholder = '••••••••••••',
  required = false,
  autoComplete,
  className = '',
  compact = false,
}) => {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative">
      <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-400">
        <Lock className={compact ? 'h-4 w-4' : 'h-5 w-5'} />
      </div>
      <input
        type={visible ? 'text' : 'password'}
        name={name}
        required={required}
        value={value}
        onChange={onChange}
        autoComplete={autoComplete}
        placeholder={placeholder}
        className={
          className ||
          `block w-full rounded-xl border border-slate-200 bg-white ${
            compact ? 'py-2.5 text-xs' : 'py-3 text-sm'
          } pl-10 pr-11 text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-800 dark:bg-slate-900 dark:text-white`
        }
      />
      <button
        type="button"
        onClick={() => setVisible((prev) => !prev)}
        aria-label={visible ? 'Hide password' : 'Show password'}
        title={visible ? 'Hide password' : 'Show password'}
        className="absolute inset-y-0 right-0 flex items-center pr-3 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 focus:outline-none"
      >
        {visible ? (
          <EyeOff className={compact ? 'h-4 w-4' : 'h-5 w-5'} />
        ) : (
          <Eye className={compact ? 'h-4 w-4' : 'h-5 w-5'} />
        )}
      </button>
    </div>
  );
};

export default PasswordInput;
