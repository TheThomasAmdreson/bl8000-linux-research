// Bounded read-only export of the factory xHCI TRB-in-TD helper.
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class ExportXhciTestTrb extends GhidraScript {
	@Override
	public void run() throws Exception {
		Address start = toAddr("0xffffff8008cbcaa0");
		Function function = currentProgram.getFunctionManager().getFunctionAt(start);
		println("PROGRAM=" + currentProgram.getName());
		println("FUNCTION=" + (function == null ? "<none>" : function.getName()));
		if (function == null) return;
		println("ENTRY_VA=" + function.getEntryPoint());
		println("SIGNATURE=" + function.getSignature());
		println("BODY=" + function.getBody());
		println("RAW_BEGIN");
		InstructionIterator instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
		while (instructions.hasNext()) {
			Instruction instruction = instructions.next();
			println(instruction.getAddress() + "  " + instruction);
		}
		println("RAW_END");
		println("XREFS_IN_BEGIN");
		var addresses = function.getBody().getAddresses(true);
		while (addresses.hasNext()) {
			Address to = addresses.next();
			ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(to);
			while (refs.hasNext()) {
				Reference ref = refs.next();
				if (!function.getBody().contains(ref.getFromAddress()))
					println(ref.getFromAddress() + " -> " + to + " " + ref.getReferenceType());
			}
		}
		println("XREFS_IN_END");
		println("XREFS_OUT_BEGIN");
		instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
		while (instructions.hasNext()) {
			Instruction instruction = instructions.next();
			for (Reference ref : currentProgram.getReferenceManager().getReferencesFrom(instruction.getAddress()))
				println(ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
		}
		println("XREFS_OUT_END");
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		DecompileResults result = decompiler.decompileFunction(function, 120, monitor);
		println("PSEUDOCODE_BEGIN");
		if (result != null && result.decompileCompleted() && result.getDecompiledFunction() != null)
			println(result.getDecompiledFunction().getC());
		else println("DECOMPILE_FAILED: " + (result == null ? "null result" : result.getErrorMessage()));
		println("PSEUDOCODE_END");
		decompiler.dispose();
	}
}
