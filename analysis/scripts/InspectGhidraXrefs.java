// Read-only bounded incoming-reference query against the saved analysis.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;

public class InspectGhidraXrefs extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 2) {
			printerr("Usage: InspectGhidraXrefs.java <output-file> <target-address>");
			return;
		}
		Address target = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[1]);
		try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			out.println("target=" + target);
			out.println("from\tfunction\ttype");
			ReferenceIterator refs = currentProgram.getReferenceManager()
				.getReferencesTo(target);
			int count = 0;
			while (refs.hasNext()) {
				Reference ref = refs.next();
				Function function = currentProgram.getFunctionManager()
					.getFunctionContaining(ref.getFromAddress());
				out.println(ref.getFromAddress() + "\t"
					+ (function == null ? "<no containing function>" : function.getName(true))
					+ "\t" + ref.getReferenceType());
				count++;
			}
			out.println("incoming_references=" + count);
		}
	}
}
