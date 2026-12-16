// Read-only census of selected immediate operands in the saved factory Image.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.scalar.Scalar;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;
import java.util.HashSet;
import java.util.Set;

public class InspectMtu3OffsetScalars extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 1) {
			printerr("Usage: InspectMtu3OffsetScalars.java <output-file>");
			return;
		}
		Set<Long> wanted = new HashSet<Long>();
		for (long value : new long[] { 0x48, 0x98, 0xa8, 0xf8, 0x108 })
			wanted.add(value);
		try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			out.println("scope=all instructions in the SSUSB OTG switch VA window ffffff8008cad000..ffffff8008cadfff; selected scalar operands");
			Listing listing = currentProgram.getListing();
			int hits = 0;
			for (Instruction instruction : listing.getInstructions(true)) {
				Function function = currentProgram.getFunctionManager()
					.getFunctionContaining(instruction.getAddress());
				if (!instruction.getAddress().toString().startsWith("ffffff8008cad"))
					continue;
				boolean match = false;
				for (int operand = 0; operand < instruction.getNumOperands(); operand++) {
					for (Object object : instruction.getOpObjects(operand)) {
						if (object instanceof Scalar && wanted.contains(
							((Scalar) object).getUnsignedValue()))
							match = true;
					}
				}
				if (match) {
					out.println(instruction.getAddress() + "  "
						+ (function == null ? "<no containing function>" : function.getName(true))
						+ "  " + instruction);
					hits++;
				}
			}
			out.println("matching_instructions=" + hits);
		}
	}
}
