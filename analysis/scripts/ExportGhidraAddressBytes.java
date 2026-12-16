import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import java.io.PrintWriter;

/** Read-only byte/reference export for a small list of exact saved-program addresses. */
public class ExportGhidraAddressBytes extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length < 2) throw new IllegalArgumentException("<output-file> <address>...");
		try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			for (int n = 1; n < args.length; n++) {
				Address address = currentProgram.getAddressFactory()
					.getDefaultAddressSpace().getAddress(args[n]);
				Instruction instruction = currentProgram.getListing().getInstructionAt(address);
				Data data = currentProgram.getListing().getDataAt(address);
				byte[] bytes = new byte[96];
				int count = currentProgram.getMemory().getBytes(address, bytes);
				StringBuilder hex = new StringBuilder();
				for (int i = 0; i < count; i++) hex.append(String.format("%02x", bytes[i] & 0xff));
				out.println("\n=== " + address + " ===");
				out.println("instruction=" + (instruction == null ? "<none>" : instruction));
				out.println("data=" + (data == null ? "<none>" : data));
				out.println("bytes_read=" + count + " hex=" + hex);
				ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(address);
				while (refs.hasNext()) {
					Reference ref = refs.next();
					out.println("xref-from=" + ref.getFromAddress() + " type=" + ref.getReferenceType());
				}
			}
		}
	}
}
