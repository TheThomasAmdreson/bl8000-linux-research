// Read-only single-instruction branch targets for saved Image CFI entries.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;

public class InspectGhidraBranches extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 1) throw new IllegalArgumentException("<output-file>");
		String[] entries = {
			"ffffff80092741f0", "ffffff8009267430",
			"ffffff8009274bf4", "ffffff8009267724",
			"ffffff8009274b8c", "ffffff8009267520"
		};
		try (java.io.PrintWriter out = new java.io.PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			for (String text : entries) {
				Address address = currentProgram.getAddressFactory()
					.getDefaultAddressSpace().getAddress(text);
				Instruction instruction = currentProgram.getListing().getInstructionAt(address);
				Function owner = currentProgram.getFunctionManager().getFunctionContaining(address);
				out.println("entry=" + address + " owner=" +
					(owner == null ? "<none>" : owner.getName(true)) + " instruction=" + instruction);
				if (instruction != null) {
					for (Reference ref : instruction.getReferencesFrom())
						out.println("  ref=" + ref.getReferenceType() + " target=" + ref.getToAddress());
				}
			}
		}
	}
}
