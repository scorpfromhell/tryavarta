import Lean
import TryavartaPolicy

open Lean

run_cmd do
  let env ← getEnv
  let auditedModules := env.header.moduleNames.filter fun moduleName =>
    moduleName == `TryavartaPolicy ||
      (moduleName.toString.startsWith "TryavartaPolicy.")
  let auditedModuleIdxs := auditedModules.filterMap env.getModuleIdx?
  for (declName, info) in env.constants.toList do
    let inAuditedModule :=
      match env.getModuleIdxFor? declName with
      | some moduleIdx => auditedModuleIdxs.contains moduleIdx
      | none => false
    if inAuditedModule then
      let axioms ← collectAxioms declName
      let dependencies := info.type.getUsedConstants ++
        ((info.value? true).map Expr.getUsedConstants |>.getD #[])
      let dependencies := ((dependencies.filter (· != declName)).toList.eraseDups.map Name.toString).mergeSort (· <= ·)
      let axiomNames := (axioms.toList.map Name.toString).mergeSort (· <= ·)
      let row := String.intercalate "\t" [
        "DECL",
        declName.toString,
        if info.isTheorem then "theorem" else "declaration",
        if info.isAxiom then "axiom" else "non_axiom",
        String.intercalate "," axiomNames,
        String.intercalate "," dependencies
      ]
      logInfo m!"{row}"
