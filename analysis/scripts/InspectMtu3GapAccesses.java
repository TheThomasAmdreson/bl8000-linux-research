// Read-only census for immediate offsets that could address the two unknown
// otg_switch layout intervals (SSUSB-relative +0xa8..+0xb7 and +0xf8..+0x107,
// or otg_switch-relative +0x48..+0x57 and +0x98..+0xa7).
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Function;
import ghidra.program.model.scalar.Scalar;
import java.io.PrintWriter;

public class InspectMtu3GapAccesses extends GhidraScript {
	private boolean selected(long value) {
		return (value >= 0xa8 && value <= 0xb7) ||
			(value >= 0xf8 && value <= 0x107) ||
			(value >= 0x48 && value <= 0x57) ||
			(value >= 0x98 && value <= 0xa7);
	}

	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 1) {
			printerr("Usage: InspectMtu3GapAccesses.java <output-file>");
			return;
		}
		try (PrintWriter out = new PrintWriter(args[0], "UTF-8")) {
			out.println("program=" + currentProgram.getName());
			out.println("scope=all analyzed Image instructions; immediates in candidate struct-offset windows");
			out.println("candidate_ssusb_offsets=0xa8..0xb7,0xf8..0x107");
			out.println("candidate_otg_offsets=0x48..0x57,0x98..0xa7");
			int matches = 0;
			for (Instruction instruction : currentProgram.getListing().getInstructions(true)) {
				boolean match = false;
				StringBuilder values = new StringBuilder();
				for (int operand = 0; operand < instruction.getNumOperands(); operand++) {
					for (Object object : instruction.getOpObjects(operand)) {
						if (object instanceof Scalar) {
							long value = ((Scalar)object).getUnsignedValue();
						if (selected(value)) {
							if (values.length() != 0) values.append(",");
							values.append("op").append(operand).append("=0x")
								.append(Long.toHexString(value));
							match = true;
						}
					}
					}
				}
				if (match) {
					Function function = currentProgram.getFunctionManager()
						.getFunctionContaining(instruction.getAddress());
					out.println(instruction.getAddress() + "  " +
						(function == null ? "<no containing function>" : function.getName(true)) +
						"  [" + values + "]  " + instruction);
					matches++;
				}
			}
			out.println("matching_instructions=" + matches);
		}
	}
}
