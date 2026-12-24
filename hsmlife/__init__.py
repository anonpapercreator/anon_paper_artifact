"""hsmlife: file lifetimes and migration timing on HSM file systems.

Stages (each also a subcommand of the `hsmlife` command):
  reduce      Storage Scale audit logs -> reduced event records (hsmlife.reduce_audit)
  lifecycles  reduced records -> one row per file lifecycle (hsmlife.lifecycles)
  survival    lifecycles -> Kaplan-Meier survival curves by volume and by count (hsmlife.survival)
  evaluate    survival curve -> archive writes and exposure of a policy (a, p) in closed form (hsmlife.model)
  replay      lifecycles + logged policy runs -> archive writes and exposure, without a model (hsmlife.replay)
  example     an end-to-end run on synthetic audit logs (hsmlife.example)

Site-specific values (the observation window, the age threshold, the archive-node name pattern and the
policy-log line format) are settings (hsmlife.config.Settings), read from a TOML file.
"""
__version__ = "1.0.0"
