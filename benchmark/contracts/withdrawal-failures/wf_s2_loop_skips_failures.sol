// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: loop records failures and continues; one bad recipient cannot block the rest.
contract SkipFailures {
    address[] public recipients;
    mapping(uint256 => bool) public failed;
    function add() external payable { recipients.push(msg.sender); }
    function distribute() external {
        uint256 per = address(this).balance / recipients.length;
        for (uint256 i = 0; i < recipients.length; i++) {
            (bool ok, ) = recipients[i].call{value: per}("");
            if (!ok) { failed[i] = true; }
        }
    }
}
