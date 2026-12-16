// Export instructions already present in an existing Ghidra Listing.
// Does not disassemble, create functions, or modify the program.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class ExportInstructionRange extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 3) {
			println("Usage: <output-file> <start-address> <end-address-inclusive>");
			return;
		}
		Address start = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[1]);
		Address end = currentProgram.getAddressFactory()
			.getDefaultAddressSpace().getAddress(args[2]);
		Listing listing = currentProgram.getListing();
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(
				new FileOutputStream(args[0]), "UTF-8"))) {
			out.println("program=" + currentProgram.getName());
			out.println("range=" + start + ".." + end);
			Address cursor = start;
			int count = 0;
			while (cursor.compareTo(end) <= 0) {
				Instruction instruction = listing.getInstructionAt(cursor);
				if (instruction == null) {
					out.println(cursor + ": <no pre-existing instruction>");
					break;
				}
				out.print(instruction.getAddress() + "  " +
					instruction.toString() + "  bytes=");
				for (byte value : instruction.getBytes()) {
					out.printf("%02x", value & 0xff);
				}
				out.println();
				count++;
				Address next = instruction.getAddress().add(instruction.getLength());
				if (next.compareTo(cursor) <= 0) {
					out.println("<non-advancing instruction address>");
					break;
				}
				cursor = next;
			}
			out.println("instruction_count=" + count);
		}
	}
}
