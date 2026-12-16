// Read-only incoming/outgoing ReferenceManager edges for selected functions.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class DumpFunctionXrefs extends GhidraScript {
	@Override
	public void run() throws Exception {
		for (String arg : getScriptArgs()) {
			Address entry = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(arg);
			Function function = currentProgram.getFunctionManager().getFunctionAt(entry);
			println("FUNCTION " + entry + " " + (function == null ? "<none>" : function.getName(true)));
			if (function == null) continue;
			println("INCOMING_BEGIN");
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
			println("INCOMING_END");
			println("OUTGOING_BEGIN");
			InstructionIterator instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
			while (instructions.hasNext()) {
				Instruction instruction = instructions.next();
				for (Reference ref : currentProgram.getReferenceManager().getReferencesFrom(instruction.getAddress()))
					println(ref.getFromAddress() + " -> " + ref.getToAddress() + " " + ref.getReferenceType());
			}
			println("OUTGOING_END");
		}
	}
}
