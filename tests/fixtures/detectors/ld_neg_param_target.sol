// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract ParamTarget {
    receive() external payable {}
    function go(address t, bytes calldata d) external { (bool ok, ) = t.delegatecall(d); require(ok); }
}
