// Dump a raw Ghidra import's memory layout and function entry points.
//@category BL8000

import java.io.File;
import java.io.PrintWriter;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.mem.MemoryBlock;

public class DumpRawFirmwareFunctions extends GhidraScript {
	@Override
	public void run() throws Exception {
		String[] args = getScriptArgs();
		if (args.length != 1) {
			printerr("Usage: DumpRawFirmwareFunctions.java <output.tsv>");
			return;
		}
		try (PrintWriter out = new PrintWriter(new File(args[0]))) {
			out.println("# program\t" + currentProgram.getName());
			out.println("# language\t" + currentProgram.getLanguage().getLanguageID());
			out.println("# compiler\t" + currentProgram.getCompilerSpec().getCompilerSpecID());
			out.println("# memory blocks");
			MemoryBlock[] blocks = currentProgram.getMemory().getBlocks();
			for (MemoryBlock block : blocks) {
				out.println("# block\t" + block.getName() + "\t" + block.getStart()
					+ "\t" + block.getEnd() + "\t" + block.getSize()
					+ "\t" + block.isInitialized());
			}
			out.println("entry\tname\tbody_bytes\tthunk\texternal");
			FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
			int count = 0;
			while (functions.hasNext()) {
				monitor.checkCancelled();
				Function function = functions.next();
				out.println(function.getEntryPoint() + "\t" + function.getName() + "\t"
					+ function.getBody().getNumAddresses() + "\t" + function.isThunk()
					+ "\t" + function.isExternal());
				count++;
			}
			out.println("# function_count\t" + count);
		}
	}
}
