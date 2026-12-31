import Lean
import TryavartaPolicy

open Lean

private def forbiddenAtoms : List String :=
  ["axiom", "sorry", "admit", "unsafe", "implemented_by", "extern"]

private partial def collectForbiddenAtoms (stx : Syntax) (acc : Array (Nat × String)) :
    Array (Nat × String) :=
  let acc' :=
    if stx.isAtom && forbiddenAtoms.contains stx.getAtomVal then
      acc.push ((stx.getPos?.getD 0).byteIdx, stx.getAtomVal)
    else
      acc
  stx.getArgs.foldl (fun a child => collectForbiddenAtoms child a) acc'

private def scanSourceAst (env : Environment) (formalDir : System.FilePath) (mod : Name) :
    IO (Array (Nat × String)) := do
  let relPath := System.FilePath.mk ((mod.toString.replace "." "/") ++ ".lean")
  let path := formalDir / relPath
  unless (← path.pathExists) do
    throw <| IO.userError s!"missing source file for module {mod}: {path}"
  let text ← IO.FS.readFile path
  let tree ← Parser.testParseModule env path.toString text
  let fileMap := FileMap.ofString text
  let rawHits := collectForbiddenAtoms tree #[]
  return rawHits.map fun (offset, tok) => ((fileMap.toPosition ⟨offset⟩).line, tok)

run_cmd do
  let env ← getEnv
  let formalDir :=
    match (← IO.getEnv "TRYAVARTA_FORMAL_DIR") with
    | some raw => System.FilePath.mk raw
    | none => System.FilePath.mk "specs/formal"
  let auditedModules := env.header.moduleNames.filter fun moduleName =>
    moduleName == `TryavartaPolicy ||
      (moduleName.toString.startsWith "TryavartaPolicy.")
  for mod in env.header.moduleNames, data in env.header.moduleData do
    if auditedModules.contains mod then
      let imports := (data.imports.toList.map (·.module.toString)).mergeSort (· <= ·)
      let modRow := String.intercalate "\t" [
        "MODULE",
        mod.toString,
        String.intercalate "," imports
      ]
      logInfo m!"{modRow}"
      let badHits ← scanSourceAst env formalDir mod
      for (lineNo, tok) in badHits do
        let row := String.intercalate "\t" [
          "SOURCE_BAD",
          mod.toString,
          toString lineNo,
          tok
        ]
        logInfo m!"{row}"
      for c in data.constants do
        let declName := c.name
        let origKind := getOriginalConstKind? env declName
        let isOrigAxiom :=
          match origKind with
          | some .axiom => true
          | _ => c.isAxiom
        let isOrigThm :=
          (wasOriginallyTheorem env declName) || c.isTheorem
        let isPublicThm :=
          isOrigThm && !isPrivateName declName && !env.isProjectionFn declName &&
            (← findDeclarationRangesCore? declName).isSome
        let hasSorryFlag := c.type.hasSorry || (c.value? true).any Expr.hasSorry
        let axioms ← collectAxioms declName
        let depSet := c.getUsedConstantsAsSet.erase declName
        let dependencies := (depSet.toList.map Name.toString).mergeSort (· <= ·)
        let axiomNames := (axioms.toList.map Name.toString).mergeSort (· <= ·)
        let row := String.intercalate "\t" [
          "DECL",
          declName.toString,
          if isOrigThm then "theorem" else "declaration",
          if isOrigAxiom then "axiom" else "non_axiom",
          if hasSorryFlag then "sorry" else "no_sorry",
          if isPublicThm then "public_theorem" else "other",
          String.intercalate "," axiomNames,
          String.intercalate "," dependencies
        ]
        logInfo m!"{row}"
