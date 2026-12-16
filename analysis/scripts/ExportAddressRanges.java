// Read-only instruction/xref export for code whose Ghidra Function object is absent.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;

public class ExportAddressRanges extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length < 2 || (args.length % 2) != 0)
			throw new IllegalArgumentException("<start-va> <end-va-exclusive> ...");
		for (int i = 0; i < args.length; i += 2) {
			Address start = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(args[i]);
			Address end = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(args[i + 1]);
			println("RANGE " + start + ".." + end);
			InstructionIterator it = currentProgram.getListing().getInstructions(start, true);
			while (it.hasNext()) {
				Instruction ins = it.next();
				if (ins.getAddress().compareTo(end) >= 0) break;
				println(ins.getAddress() + "  " + ins);
				for (Reference ref : currentProgram.getReferenceManager().getReferencesFrom(ins.getAddress()))
					println("  XREF " + ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
			}
			println("ENTRY_XREFS " + start);
			var refs = currentProgram.getReferenceManager().getReferencesTo(start);
			while (refs.hasNext()) {
				Reference ref = refs.next();
				println("  " + ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
			}
		}
	}
}
