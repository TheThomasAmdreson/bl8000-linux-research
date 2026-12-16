// Export bytes from memory in an already analyzed Ghidra project (read-only).
// Usage: <output-file> <address> <length>
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;

public class ExportMemoryBytes extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 3) throw new IllegalArgumentException("<output> <address> <length>");
		Address start = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(args[1]);
		int length = Integer.decode(args[2]);
		byte[] bytes = new byte[length];
		int count = currentProgram.getMemory().getBytes(start, bytes);
		try (PrintWriter out = new PrintWriter(new OutputStreamWriter(new FileOutputStream(args[0]), "UTF-8"))) {
			out.println("address=" + start + " requested=" + length + " read=" + count);
			for (int i = 0; i < count; i++) {
				if ((i & 15) == 0) out.printf("%s: ", start.add(i));
				out.printf("%02x%s", bytes[i] & 0xff, ((i & 15) == 15 || i + 1 == count) ? "\n" : " ");
			}
		}
	}
}
